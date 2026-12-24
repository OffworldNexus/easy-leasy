//! Conversion of the Python time sets.
//!
//! This is done on each call, because time sets can be modified at any time. It
//! costs much less than what the search saves.

use std::collections::HashMap;
use std::sync::Mutex;

use pyo3::intern;
use pyo3::prelude::*;
use pyo3::types::PyBytes;

use crate::Failure;
use crate::evaluate::{HourRange, Node, Program};
use crate::zone::{DAY, SECOND, Zone};

/// Deeper expressions are left to Python, which knows how to fail properly.
const MAX_DEPTH: usize = 400;

const WEEKDAYS: [&str; 7] = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
const MONTHS: [&str; 12] = [
    "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec",
];

#[derive(Clone, Copy)]
enum Class {
    Always,
    Never,
    Constant,
    WeekDay,
    Day,
    Month,
    HourRange,
    Union,
    Intersection,
    Difference,
    SymmetricDifference,
    Complement,
    InTimezone,
}

const CLASSES: [(&str, Class); 13] = [
    ("Always", Class::Always),
    ("Never", Class::Never),
    ("Constant", Class::Constant),
    ("WeekDay", Class::WeekDay),
    ("Day", Class::Day),
    ("Month", Class::Month),
    ("HourRange", Class::HourRange),
    ("Union", Class::Union),
    ("Intersection", Class::Intersection),
    ("Difference", Class::Difference),
    ("SymmetricDifference", Class::SymmetricDifference),
    ("Complement", Class::Complement),
    ("InTimezone", Class::InTimezone),
];

pub struct Compiler {
    /// By address, the classes being kept alive by the list next to it.
    classes: HashMap<usize, Class>,
    _keep_alive: Vec<Py<PyAny>>,
    keep_duration: Py<PyAny>,
    stick_to_begin: Py<PyAny>,
    load_timezone: Py<PyAny>,
    /// By address as well. Parsing the timezone data is expensive.
    zones: Mutex<HashMap<usize, (Py<PyAny>, Zone)>>,
}

impl Compiler {
    pub fn new(module: &Bound<'_, PyAny>, load_timezone: Py<PyAny>) -> PyResult<Self> {
        let mut classes = HashMap::new();
        let mut keep_alive = Vec::new();

        for (name, class) in CLASSES {
            let object = module.getattr(name)?;
            classes.insert(object.as_ptr() as usize, class);
            keep_alive.push(object.unbind());
        }

        Ok(Self {
            classes,
            _keep_alive: keep_alive,
            keep_duration: module
                .getattr("DstStretch")?
                .getattr("KEEP_DURATION")?
                .unbind(),
            stick_to_begin: module
                .getattr("DstStick")?
                .getattr("STICK_TO_BEGIN")?
                .unbind(),
            load_timezone,
            zones: Mutex::default(),
        })
    }

    pub fn compile(
        &self,
        time_set: &Bound<'_, PyAny>,
        tz: &Bound<'_, PyAny>,
    ) -> Result<Program, Failure> {
        let mut compilation = Compilation {
            compiler: self,
            program: Program {
                nodes: Vec::new(),
                zones: Vec::new(),
            },
            nodes: HashMap::new(),
            zones: HashMap::new(),
        };
        let zone = compilation.zone(tz)?;
        compilation.node(time_set, zone, 0)?;

        Ok(compilation.program)
    }

    fn load_zone(&self, tz: &Bound<'_, PyAny>) -> Result<Zone, Failure> {
        let address = tz.as_ptr() as usize;

        if let Some((_, zone)) = self.zones.lock().unwrap().get(&address) {
            return Ok(zone.clone());
        }

        let loaded = self.load_timezone.bind(tz.py()).call1((tz,))?;

        if loaded.is_none() {
            return Err(Failure::Unsupported);
        }

        if let Ok(offset) = loaded.extract::<i32>() {
            return Zone::fixed(offset).ok_or(Failure::Unsupported);
        }

        let (name, data): (String, Bound<'_, PyBytes>) = loaded.extract()?;
        let zone = Zone::tzif(&name, data.as_bytes()).ok_or(Failure::Unsupported)?;
        let entry = (tz.clone().unbind(), zone.clone());
        self.zones.lock().unwrap().insert(address, entry);

        Ok(zone)
    }
}

struct Compilation<'a> {
    compiler: &'a Compiler,
    program: Program,
    /// Nodes which are already compiled, by address and timezone, because
    /// variables can be used several times.
    nodes: HashMap<(usize, usize), usize>,
    zones: HashMap<usize, usize>,
}

impl Compilation<'_> {
    fn zone(&mut self, tz: &Bound<'_, PyAny>) -> Result<usize, Failure> {
        let address = tz.as_ptr() as usize;

        if let Some(index) = self.zones.get(&address) {
            return Ok(*index);
        }

        self.program.zones.push(self.compiler.load_zone(tz)?);
        let index = self.program.zones.len() - 1;
        self.zones.insert(address, index);

        Ok(index)
    }

    fn node(
        &mut self,
        time_set: &Bound<'_, PyAny>,
        zone: usize,
        depth: usize,
    ) -> Result<usize, Failure> {
        let py = time_set.py();
        let key = (time_set.as_ptr() as usize, zone);

        if let Some(index) = self.nodes.get(&key) {
            return Ok(*index);
        }

        // Subclasses can have their own behaviour, only take the exact types
        let class = self
            .compiler
            .classes
            .get(&(time_set.get_type().as_ptr() as usize))
            .ok_or(Failure::Unsupported)?;

        if depth > MAX_DEPTH {
            return Err(Failure::Unsupported);
        }

        let mut operand = |name| {
            let operand = time_set.getattr(name)?;
            self.node(&operand, zone, depth + 1)
        };

        let node = match class {
            Class::Always => Node::Constant(true),
            Class::Never => Node::Constant(false),
            Class::Constant => Node::Constant(supported(
                time_set.getattr(intern!(py, "value"))?.extract(),
            )?),
            Class::WeekDay => {
                let day = time_set.getattr(intern!(py, "day"))?;
                Node::WeekDay(zone, position(&WEEKDAYS, &day)?)
            }
            Class::Day => {
                let day: u8 = supported(time_set.getattr(intern!(py, "day"))?.extract())?;

                if !(1..=31).contains(&day) {
                    return Err(Failure::Unsupported);
                }

                Node::Day(zone, day)
            }
            Class::Month => {
                let month = time_set.getattr(intern!(py, "month"))?;
                Node::Month(zone, position(&MONTHS, &month)? + 1)
            }
            Class::HourRange => Node::HourRange(zone, self.hour_range(time_set)?),
            Class::Union => Node::Union(operand(intern!(py, "a"))?, operand(intern!(py, "b"))?),
            Class::Intersection => {
                Node::Intersection(operand(intern!(py, "a"))?, operand(intern!(py, "b"))?)
            }
            Class::Difference => {
                Node::Difference(operand(intern!(py, "a"))?, operand(intern!(py, "b"))?)
            }
            Class::SymmetricDifference => {
                Node::SymmetricDifference(operand(intern!(py, "a"))?, operand(intern!(py, "b"))?)
            }
            Class::Complement => Node::Complement(operand(intern!(py, "a"))?),
            Class::InTimezone => {
                let zone = self.zone(&time_set.getattr(intern!(py, "timezone"))?)?;
                let index = self.node(&time_set.getattr(intern!(py, "a"))?, zone, depth + 1)?;
                // Complementing twice keeps the root at the end of the program,
                // even if the operand was already compiled
                self.program.nodes.push(Node::Complement(index));
                Node::Complement(self.program.nodes.len() - 1)
            }
        };

        self.program.nodes.push(node);
        let index = self.program.nodes.len() - 1;
        self.nodes.insert(key, index);

        Ok(index)
    }

    fn hour_range(&self, range: &Bound<'_, PyAny>) -> Result<HourRange, Failure> {
        let py = range.py();
        let time = |name| {
            let hour = range.getattr(name)?;
            let hours: u8 = supported(hour.getattr(intern!(py, "hour"))?.extract())?;
            let minutes: u8 = supported(hour.getattr(intern!(py, "minute"))?.extract())?;

            Ok::<_, Failure>((i64::from(hours) * 3600 + i64::from(minutes) * 60) * SECOND)
        };
        let begin = time(intern!(py, "hour_begin"))?;
        let end = match time(intern!(py, "hour_end"))? {
            0 => DAY,
            end => end,
        };

        if end <= begin {
            return Err(Failure::Unsupported);
        }

        Ok(HourRange {
            begin,
            end,
            keep_duration: range
                .getattr(intern!(py, "dst_stretch"))?
                .is(&self.compiler.keep_duration),
            stick_to_begin: range
                .getattr(intern!(py, "dst_stick"))?
                .is(&self.compiler.stick_to_begin),
        })
    }
}

/// Python deals with the values that don't have the expected type.
fn supported<T, E>(result: Result<T, E>) -> Result<T, Failure> {
    result.map_err(|_| Failure::Unsupported)
}

fn position(names: &[&str], value: &Bound<'_, PyAny>) -> Result<u8, Failure> {
    let value: String = supported(value.extract())?;

    names
        .iter()
        .position(|name| *name == value)
        .map(|index| index as u8)
        .ok_or(Failure::Unsupported)
}
