//! The search itself, same as `_evaluation.py` and `_base.py`.

use crate::Failure;
use crate::calendar::{add_months, civil_from_days, days_from_civil, days_in_month, weekday};
use crate::zone::{DAY, Zone};

/// A time set, with its operands as indices in the program and with the index of
/// the timezone in which it has to be evaluated.
#[derive(Clone, Copy)]
pub enum Node {
    Constant(bool),
    WeekDay(usize, u8),
    Day(usize, u8),
    Month(usize, u8),
    HourRange(usize, HourRange),
    Union(usize, usize),
    Intersection(usize, usize),
    Difference(usize, usize),
    SymmetricDifference(usize, usize),
    Complement(usize),
}

/// Times are in microseconds since midnight.
#[derive(Clone, Copy)]
pub struct HourRange {
    pub begin: i64,
    pub end: i64,
    pub keep_duration: bool,
    pub stick_to_begin: bool,
}

impl HourRange {
    /// Instants at which the range of a given day begins and ends.
    fn on(&self, day: i64, zone: &Zone) -> Result<(i64, i64), Failure> {
        let mut begin = day * DAY + self.begin;
        let mut end = day * DAY + self.end;

        if !zone.has_change(day)? {
            return Ok((zone.instant(begin, false)?, zone.instant(end, false)?));
        }

        let duration = self.end - self.begin;

        if zone.is_skipped(begin)? {
            begin = zone.resolve_skipped(begin)?;

            if self.keep_duration {
                end = begin + duration;
            }
        }

        // When the end is repeated, the last one counts
        let end = if zone.is_skipped(end)? {
            zone.instant(zone.resolve_skipped(end)?, false)?
        } else {
            zone.instant(end, true)?
        };
        let begin = zone.instant(begin, false)?;

        Ok(if !self.keep_duration {
            (begin, end)
        } else if self.stick_to_begin {
            (begin, begin + duration)
        } else {
            (end - duration, end)
        })
    }

    fn next(&self, now: i64, today: i64, zone: &Zone) -> Result<(bool, i64), Failure> {
        let mut day = today - 1;

        loop {
            let (begin, end) = self.on(day, zone)?;

            if now < end {
                return Ok(if now < begin {
                    (false, begin)
                } else {
                    (true, end)
                });
            }

            day += 1;
        }
    }

    fn previous(&self, now: i64, today: i64, zone: &Zone) -> Result<i64, Failure> {
        let mut day = today + 1;

        loop {
            let (begin, end) = self.on(day, zone)?;

            if now >= end {
                return Ok(end);
            } else if now >= begin {
                return Ok(begin);
            }

            day -= 1;
        }
    }
}

/// An expression ready to be evaluated. Operands come before the operations
/// which use them, hence the last node is the root.
pub struct Program {
    pub nodes: Vec<Node>,
    pub zones: Vec<Zone>,
}

impl Program {
    pub fn value_at(&self, now: i64) -> Result<bool, Failure> {
        let mut values = Vec::with_capacity(self.nodes.len());

        for node in &self.nodes {
            let value = match *node {
                Node::Union(a, b) => values[a] || values[b],
                Node::Intersection(a, b) => values[a] && values[b],
                Node::Difference(a, b) => values[a] && !values[b],
                Node::SymmetricDifference(a, b) => values[a] != values[b],
                Node::Complement(a) => !values[a],
                rule => self.rule_value(rule, now)?,
            };
            values.push(value);
        }

        Ok(values.pop().unwrap_or_default())
    }

    fn rule_value(&self, rule: Node, now: i64) -> Result<bool, Failure> {
        let day = |zone: usize| Ok::<_, Failure>(self.zones[zone].wall(now)?.div_euclid(DAY));

        Ok(match rule {
            Node::Constant(value) => value,
            Node::WeekDay(zone, target) => weekday(day(zone)?) == target,
            Node::Day(zone, target) => civil_from_days(day(zone)?).2 == target,
            Node::Month(zone, target) => civil_from_days(day(zone)?).1 == target,
            Node::HourRange(zone, range) => range.next(now, day(zone)?, &self.zones[zone])?.0,
            _ => unreachable!("operations are handled by the callers"),
        })
    }

    /// Instant until which the value of a rule holds, or since which if going
    /// backwards.
    fn rule_bound(&self, rule: Node, now: i64, backwards: bool) -> Result<Option<i64>, Failure> {
        let (Node::WeekDay(zone, _)
        | Node::Day(zone, _)
        | Node::Month(zone, _)
        | Node::HourRange(zone, _)) = rule
        else {
            return Ok(None);
        };
        let zone = &self.zones[zone];
        let today = zone.wall(now)?.div_euclid(DAY);
        let (year, month, day) = civil_from_days(today);

        let bound = match (rule, backwards) {
            (Node::WeekDay(_, target), false) => {
                let days = (i64::from(target) - i64::from(weekday(today))).rem_euclid(7);
                today + if days == 0 { 1 } else { days }
            }
            (Node::WeekDay(_, target), true) => {
                let days = (i64::from(weekday(today)) - i64::from(target)).rem_euclid(7);
                today - (days - 1).max(0)
            }
            (Node::Day(_, target), false) if day == target => today + 1,
            (Node::Day(_, target), true) if day == target => today,
            (Node::Day(_, target), _) => {
                let step = if backwards { -1 } else { 1 };
                let is_this_month = if backwards {
                    day > target
                } else {
                    day < target
                };
                let (mut year, mut month) = if is_this_month {
                    (year, month)
                } else {
                    add_months(year, month, step)
                };

                // Skip the months that don't have this day
                while target > days_in_month(year, month) {
                    (year, month) = add_months(year, month, step);
                }

                days_from_civil(year, month, target) + i64::from(backwards)
            }
            (Node::Month(_, target), _) => {
                let months = if backwards {
                    let months = (i64::from(month) - i64::from(target)).rem_euclid(12);
                    -(months - 1).max(0)
                } else {
                    let months = (i64::from(target) - i64::from(month)).rem_euclid(12);
                    if months == 0 { 1 } else { months }
                };
                let (year, month) = add_months(year, month, months);
                days_from_civil(year, month, 1)
            }
            (Node::HourRange(_, range), false) => {
                return Ok(Some(range.next(now, today, zone)?.1));
            }
            (Node::HourRange(_, range), true) => {
                return Ok(Some(range.previous(now, today, zone)?));
            }
            _ => return Ok(None),
        };

        zone.midnight(bound).map(Some)
    }
}

/// A value, and the distance up to which it holds (None if it is forever).
#[derive(Clone, Copy)]
struct Span {
    value: bool,
    reach: Option<i64>,
}

impl Span {
    fn negate(self) -> Self {
        Self {
            value: !self.value,
            ..self
        }
    }

    fn outlasts(self, other: Self) -> bool {
        match (self.reach, other.reach) {
            (None, _) => true,
            (Some(_), None) => false,
            (Some(a), Some(b)) => a > b,
        }
    }

    fn any_of(a: Self, b: Self) -> Self {
        match (a.value, b.value) {
            (true, false) => a,
            (false, true) => b,
            // The most durable if both are true, the least if both are false
            (both, _) => {
                if a.outlasts(b) == both {
                    a
                } else {
                    b
                }
            }
        }
    }

    fn differ(a: Self, b: Self) -> Self {
        Self {
            value: a.value != b.value,
            reach: if a.outlasts(b) { b.reach } else { a.reach },
        }
    }
}

pub struct Evaluation<'a> {
    program: &'a Program,
    start: i64,
    backwards: bool,
    distance: i64,
    spans: Vec<Option<Span>>,
}

impl<'a> Evaluation<'a> {
    pub fn new(program: &'a Program, start: i64, backwards: bool) -> Self {
        Self {
            program,
            start,
            backwards,
            distance: 0,
            spans: vec![None; program.nodes.len()],
        }
    }

    fn instant_at(&self, distance: i64) -> i64 {
        if self.backwards {
            self.start - distance
        } else {
            self.start + distance
        }
    }

    fn span(&mut self, index: usize) -> Result<Span, Failure> {
        if let Some(span) = self.spans[index]
            && span.reach.is_none_or(|reach| reach > self.distance)
        {
            return Ok(span);
        }

        let span = match self.program.nodes[index] {
            Node::Union(a, b) => Span::any_of(self.span(a)?, self.span(b)?),
            Node::Intersection(a, b) => {
                Span::any_of(self.span(a)?.negate(), self.span(b)?.negate()).negate()
            }
            Node::Difference(a, b) => Span::any_of(self.span(a)?.negate(), self.span(b)?).negate(),
            Node::SymmetricDifference(a, b) => Span::differ(self.span(a)?, self.span(b)?),
            Node::Complement(a) => self.span(a)?.negate(),
            rule => {
                // Going backwards, look at the period right before the change
                let now = self.instant_at(self.distance) - i64::from(self.backwards);
                let bound = self.program.rule_bound(rule, now, self.backwards)?;

                Span {
                    value: self.program.rule_value(rule, now)?,
                    reach: bound.map(|bound| (bound - self.start).abs()),
                }
            }
        };
        self.spans[index] = Some(span);

        Ok(span)
    }

    pub fn find_change(mut self, max_steps: usize, horizon: i64) -> Result<Option<i64>, Failure> {
        let root = self.program.nodes.len() - 1;
        let mut span = self.span(root)?;
        let start_value = span.value;

        for _ in 0..max_steps {
            let Some(reach) = span.reach.filter(|reach| *reach <= horizon) else {
                return Ok(None);
            };

            self.distance = reach;
            span = self.span(root)?;

            if span.value != start_value {
                return Ok(Some(self.instant_at(reach)));
            }
        }

        Ok(None)
    }
}
