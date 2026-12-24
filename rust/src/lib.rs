//! Rust engine for easy-leasy.
//!
//! It gives the same results as the Python implementation, which stays the
//! reference: see `_evaluation.py` for how the search works. Whatever is not
//! supported here (custom time sets, exotic timezones, dates that Python cannot
//! represent) returns `NotImplemented`, and Python does the work instead.

mod calendar;
mod compile;
mod evaluate;
mod zone;

use pyo3::IntoPyObjectExt;
use pyo3::prelude::*;
use pyo3::types::PyNotImplemented;

use compile::Compiler;
use evaluate::Evaluation;

/// Why the work has to be left to Python.
pub enum Failure {
    Unsupported,
    Python(PyErr),
}

impl From<PyErr> for Failure {
    fn from(error: PyErr) -> Self {
        Failure::Python(error)
    }
}

/// Converts a result to Python, using `NotImplemented` to ask for a fallback.
fn or_fallback<'py, T: IntoPyObjectExt<'py>>(
    py: Python<'py>,
    result: Result<T, Failure>,
) -> PyResult<Bound<'py, PyAny>> {
    match result {
        Ok(value) => value.into_bound_py_any(py),
        Err(Failure::Unsupported) => Ok(PyNotImplemented::get(py).to_owned().into_any()),
        Err(Failure::Python(error)) => Err(error),
    }
}

/// Instants are given in microseconds since the Unix epoch.
#[pyclass(frozen)]
struct Engine {
    compiler: Compiler,
}

#[pymethods]
impl Engine {
    /// `classes` is the module holding the time sets, and `load_timezone`
    /// converts a tzinfo to an offset in seconds, to a `(name, TZif data)`
    /// tuple, or to None if it is not supported.
    #[new]
    fn new(classes: &Bound<'_, PyAny>, load_timezone: Py<PyAny>) -> PyResult<Self> {
        Ok(Self {
            compiler: Compiler::new(classes, load_timezone)?,
        })
    }

    fn value_at<'py>(
        &self,
        time_set: &Bound<'py, PyAny>,
        instant: i64,
        tz: &Bound<'py, PyAny>,
    ) -> PyResult<Bound<'py, PyAny>> {
        let result = self
            .compiler
            .compile(time_set, tz)
            .and_then(|program| program.value_at(instant));

        or_fallback(time_set.py(), result)
    }

    /// Gives the closest change in the requested direction, or None. The search
    /// is limited to a number of steps and to a distance.
    fn find_change<'py>(
        &self,
        time_set: &Bound<'py, PyAny>,
        instant: i64,
        tz: &Bound<'py, PyAny>,
        backwards: bool,
        max_steps: usize,
        horizon: i64,
    ) -> PyResult<Bound<'py, PyAny>> {
        let py = time_set.py();
        let result = self.compiler.compile(time_set, tz).and_then(|program| {
            py.detach(|| {
                Evaluation::new(&program, instant, backwards).find_change(max_steps, horizon)
            })
        });

        or_fallback(py, result)
    }
}

#[pymodule]
fn easy_leasy_rust(module: &Bound<'_, PyModule>) -> PyResult<()> {
    // To increase whenever the main package needs a different engine
    module.add("PROTOCOL", 1)?;
    module.add_class::<Engine>()
}
