// Integer cents in 2022..2025 order. -1 is missing. -2 denotes invalid.
// Exact fractions: preserve the prior mean, halve it, then apply the rate.
use std::io::{self, BufRead, Write};

#[derive(Clone, Copy)]
struct Ratio(i128, i128);
impl Ratio {
    fn scale(self, top: i128, bottom: i128) -> Self {
        Self(self.0 * top, self.1 * bottom)
    }
    fn excess_over(self, rhs: Self) -> Self {
        Self((self.0 * rhs.1 - rhs.0 * self.1).max(0), self.1 * rhs.1)
    }
    fn to_cents(self) -> i128 {
        self.0 / self.1 + i128::from(2 * (self.0 % self.1) >= self.1)
    }
}
fn estimate(years: [i128; 4]) -> (i128, i128) {
    if years.iter().any(|v| !(-1..=99_999_999_999).contains(v)) { return (-2, -2); }
    if years.contains(&-1) { return (-1, -1); }
    let prior = &years[..3];
    let current = Ratio(years[3], 1);
    if prior.contains(&0) { return (6, current.scale(6, 100).to_cents()); }
    let average = Ratio(prior.iter().sum(), 3);
    let base = average.scale(1, 2);
    (14, current.excess_over(base).scale(14, 100).to_cents())
}
fn main() -> io::Result<()> {
    let mut out = io::BufWriter::new(io::stdout().lock());
    for row in io::stdin().lock().lines() {
        let line = row?;
        let nums: Vec<i128> = line.split_whitespace().map(|s| s.parse().expect("expected cents")).collect();
        let (rate, value) = estimate(nums.try_into().expect("four annual fields"));
        writeln!(out, "{rate} {value}")?;
    }
    out.flush()
}
