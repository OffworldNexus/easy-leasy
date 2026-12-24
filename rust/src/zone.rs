//! Conversions between instants and wall clocks, both in microseconds, with the
//! same rules as Python around DST changes.

use jiff::Timestamp;
use jiff::civil::DateTime;
use jiff::tz::{AmbiguousOffset, Offset, TimeZone};

use crate::Failure;

pub const SECOND: i64 = 1_000_000;
pub const DAY: i64 = 86_400 * SECOND;

/// From 0001-01-01 to 9999-12-31, which is all that Python can represent.
const WALL_RANGE: std::ops::Range<i64> = -719_162 * DAY..2_932_897 * DAY;

#[derive(Clone)]
pub struct Zone(TimeZone);

impl Zone {
    pub fn fixed(seconds: i32) -> Option<Self> {
        Some(Self(TimeZone::fixed(Offset::from_seconds(seconds).ok()?)))
    }

    pub fn tzif(name: &str, data: &[u8]) -> Option<Self> {
        Some(Self(TimeZone::tzif(name, data).ok()?))
    }

    /// Wall clock at a given instant.
    pub fn wall(&self, instant: i64) -> Result<i64, Failure> {
        let timestamp = Timestamp::from_microsecond(instant).map_err(|_| Failure::Unsupported)?;
        let offset = self.0.to_offset(timestamp);

        check(instant + i64::from(offset.seconds()) * SECOND)
    }

    fn ambiguous_offset(&self, wall: i64) -> Result<AmbiguousOffset, Failure> {
        let timestamp =
            Timestamp::from_microsecond(check(wall)?).map_err(|_| Failure::Unsupported)?;
        let civil: DateTime = Offset::UTC.to_datetime(timestamp);

        Ok(self.0.to_ambiguous_timestamp(civil).offset())
    }

    /// Offset of a wall clock. If a DST change skips or repeats it then `fold`
    /// picks the offset after the change, instead of the one before.
    fn offset(&self, wall: i64, fold: bool) -> Result<i64, Failure> {
        let offset = match self.ambiguous_offset(wall)? {
            AmbiguousOffset::Unambiguous { offset } => offset,
            AmbiguousOffset::Gap { before, after } | AmbiguousOffset::Fold { before, after } => {
                if fold {
                    after
                } else {
                    before
                }
            }
        };

        Ok(i64::from(offset.seconds()) * SECOND)
    }

    /// Instant of a wall clock.
    pub fn instant(&self, wall: i64, fold: bool) -> Result<i64, Failure> {
        Ok(wall - self.offset(wall, fold)?)
    }

    /// Instant at which a day begins.
    pub fn midnight(&self, day: i64) -> Result<i64, Failure> {
        self.instant(day * DAY, false)
    }

    pub fn has_change(&self, day: i64) -> Result<bool, Failure> {
        Ok(self.offset(day * DAY, false)? != self.offset((day + 1) * DAY, false)?)
    }

    /// Tells if this wall clock is skipped by a DST change.
    pub fn is_skipped(&self, wall: i64) -> Result<bool, Failure> {
        Ok(matches!(
            self.ambiguous_offset(wall)?,
            AmbiguousOffset::Gap { .. }
        ))
    }

    /// Moves a skipped wall clock forward by the duration of the change, same as
    /// `resolve_imaginary()` from dateutil.
    pub fn resolve_skipped(&self, wall: i64) -> Result<i64, Failure> {
        Ok(wall + self.offset(wall + DAY, false)? - self.offset(wall - DAY, false)?)
    }
}

fn check(wall: i64) -> Result<i64, Failure> {
    if WALL_RANGE.contains(&wall) {
        Ok(wall)
    } else {
        Err(Failure::Unsupported)
    }
}
