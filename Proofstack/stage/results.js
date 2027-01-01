window.runs = [
 {label:'Afterwrite / 1,200 actions',stat:'720 → 0 duplicates',note:'Compared with blind retry. The tradeoff: 240 uncertain outcomes, including 120 orders that never happened.'},
 {label:'Quietline / 1,024 requests',stat:'1,024 → 124 calls',note:'Median simulated upstream work on the hot trace. All-unique requests saved zero calls and p95 was 14% slower.'},
 {label:'Cutover / 12,288 reads per mode',stat:'0 mixed versions',note:'Snapshots and locks both passed. Snapshots kept returning old permitted content during the switch.'},
 {label:'Interlock / 30 event orders',stat:'12 → 0 leaks',note:'Checking when the receipt arrived was too early. Checking each viewer at delivery preserved the authorized handoff in this model.'},
 {label:'ExampleDiff / 4 checks',stat:'0 becomes 5',note:'One fictional API changed the meaning of limit=0. The type stayed valid while the result quietly grew.'},
 {label:'Quietline / 128 readers',stat:'64 → 0 wrong replies',note:'Rechecking prior to release withheld every revoked response. All 64 unaffected readers still got theirs.'}
];
