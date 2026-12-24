//! Calendar computations on day numbers, 0 being 1970-01-01.

/// Gives the year, month and day. This is the well-known algorithm from
/// <https://howardhinnant.github.io/date_algorithms.html>.
pub fn civil_from_days(days: i64) -> (i64, u8, u8) {
    let z = days + 719_468;
    let era = z.div_euclid(146_097);
    let doe = z.rem_euclid(146_097);
    let yoe = (doe - doe / 1460 + doe / 36_524 - doe / 146_096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let day = (doy - (153 * mp + 2) / 5 + 1) as u8;
    let month = (if mp < 10 { mp + 3 } else { mp - 9 }) as u8;

    (yoe + era * 400 + i64::from(month <= 2), month, day)
}

/// Reverse of [`civil_from_days`].
pub fn days_from_civil(year: i64, month: u8, day: u8) -> i64 {
    let y = if month <= 2 { year - 1 } else { year };
    let era = y.div_euclid(400);
    let yoe = y.rem_euclid(400);
    let mp = (i64::from(month) + 9) % 12;
    let doy = (153 * mp + 2) / 5 + i64::from(day) - 1;

    era * 146_097 + yoe * 365 + yoe / 4 - yoe / 100 + doy - 719_468
}

/// Monday is 0.
pub fn weekday(days: i64) -> u8 {
    (days + 3).rem_euclid(7) as u8
}

pub fn days_in_month(year: i64, month: u8) -> u8 {
    match month {
        2 if year % 4 == 0 && (year % 100 != 0 || year % 400 == 0) => 29,
        2 => 28,
        4 | 6 | 9 | 11 => 30,
        _ => 31,
    }
}

pub fn add_months(year: i64, month: u8, months: i64) -> (i64, u8) {
    let index = i64::from(month) - 1 + months;
    (year + index.div_euclid(12), index.rem_euclid(12) as u8 + 1)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn days_round_trip() {
        // From year 1 to year 9999
        let mut expected = (1, 1, 1);

        for days in -719_162..=2_932_896 {
            assert_eq!(civil_from_days(days), expected);
            assert_eq!(days_from_civil(expected.0, expected.1, expected.2), days);

            let (year, month, day) = expected;
            expected = if day < days_in_month(year, month) {
                (year, month, day + 1)
            } else {
                let (year, month) = add_months(year, month, 1);
                (year, month, 1)
            };
        }

        assert_eq!(expected, (10_000, 1, 1));
    }

    #[test]
    fn weekdays() {
        assert_eq!(weekday(0), 3);
        assert_eq!(weekday(days_from_civil(2024, 11, 4)), 0);
    }
}
