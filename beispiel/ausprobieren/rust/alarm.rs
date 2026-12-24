// Alarm in Rust, zum Ausprobieren (Anleitung: beispiel/README.md, „Ausprobieren“). Die Grenze ist absichtlich falsch: Sie steht
// auf 30 statt auf 28 °C, und der Test fällt durch. Seinen Bericht hat cargo-nextest geschrieben: nextest.xml.

pub fn alarm(grad: f64) -> bool {
    grad > 30.0
}

#[cfg(test)]
mod tests {
    use super::*;

    // [utest~tests.alarm_ueber_28_grad~1->req~SAF-0001~1]
    #[test]
    fn alarm_ueber_28_grad() {
        assert!(alarm(28.1));
    }

    #[test]
    fn kein_alarm_bei_20_grad() {
        assert!(!alarm(20.0));
    }
}
