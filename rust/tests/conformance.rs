//! Cross-language conformance tests for every vector in `spec/phon_vectors.json`
//! and `spec/sandhi_vectors.json`, plus registry and validation coverage.

use hakka::{
    alias_count, apply_sandhi, convert, get_dialect, list_dialects, parse_syllable,
    parse_syllables, validate_syllable,
};

struct ParseCase {
    input: &'static str,
    scheme: &'static str,
    dialect: &'static str,
    onset: &'static str,
    medial: &'static str,
    nucleus: &'static str,
    coda: &'static str,
    nasalized: bool,
    tone: &'static str,
    tone_value: &'static str,
    hps_ext: &'static str,
}

const PARSE_CASES: &[ParseCase] = &[
    ParseCase {
        input: "ziim1",
        scheme: "hps_ext",
        dialect: "meixian",
        onset: "z",
        medial: "",
        nucleus: "ii",
        coda: "m",
        nasalized: false,
        tone: "1",
        tone_value: "44",
        hps_ext: "ziim1",
    },
    ParseCase {
        input: "tien1",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "t",
        medial: "i",
        nucleus: "e",
        coda: "n",
        nasalized: false,
        tone: "1",
        tone_value: "44",
        hps_ext: "tien1",
    },
    ParseCase {
        input: "ngin2",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "ng",
        medial: "",
        nucleus: "i",
        coda: "n",
        nasalized: false,
        tone: "2",
        tone_value: "11",
        hps_ext: "ngin2",
    },
    ParseCase {
        input: "eu1",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "",
        medial: "",
        nucleus: "e",
        coda: "u",
        nasalized: false,
        tone: "1",
        tone_value: "44",
        hps_ext: "eu1",
    },
    ParseCase {
        input: "m2",
        scheme: "hps_ext",
        dialect: "meixian",
        onset: "",
        medial: "",
        nucleus: "m",
        coda: "",
        nasalized: false,
        tone: "2",
        tone_value: "11",
        hps_ext: "m2",
    },
    ParseCase {
        input: "ng3",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "",
        medial: "",
        nucleus: "ng",
        coda: "",
        nasalized: false,
        tone: "3",
        tone_value: "31",
        hps_ext: "ng3",
    },
    ParseCase {
        input: "v3",
        scheme: "hps_ext",
        dialect: "dabu-baihou",
        onset: "",
        medial: "",
        nucleus: "v",
        coda: "",
        nasalized: false,
        tone: "3",
        tone_value: "31",
        hps_ext: "v3",
    },
    ParseCase {
        input: "tiann1",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "t",
        medial: "i",
        nucleus: "a",
        coda: "",
        nasalized: true,
        tone: "1",
        tone_value: "44",
        hps_ext: "tiann1",
    },
    ParseCase {
        input: "hiunnh7",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "h",
        medial: "i",
        nucleus: "u",
        coda: "h",
        nasalized: true,
        tone: "7",
        tone_value: "1",
        hps_ext: "hiunnh7",
    },
    ParseCase {
        input: "jih7",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "j",
        medial: "",
        nucleus: "i",
        coda: "h",
        nasalized: false,
        tone: "7",
        tone_value: "1",
        hps_ext: "jih7",
    },
    ParseCase {
        input: "slam1",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "sl",
        medial: "",
        nucleus: "a",
        coda: "m",
        nasalized: false,
        tone: "1",
        tone_value: "44",
        hps_ext: "slam1",
    },
    ParseCase {
        input: "ra2",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "r",
        medial: "",
        nucleus: "a",
        coda: "",
        nasalized: false,
        tone: "2",
        tone_value: "11",
        hps_ext: "ra2",
    },
    ParseCase {
        input: "'iu1",
        scheme: "hps_ext",
        dialect: "hongkong-newterritories",
        onset: "'",
        medial: "i",
        nucleus: "u",
        coda: "",
        nasalized: false,
        tone: "1",
        tone_value: "",
        hps_ext: "'iu1",
    },
    ParseCase {
        input: "id7",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "",
        medial: "",
        nucleus: "i",
        coda: "d",
        nasalized: false,
        tone: "7",
        tone_value: "1",
        hps_ext: "id7",
    },
    ParseCase {
        input: "zhye3",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "zh",
        medial: "y",
        nucleus: "e",
        coda: "",
        nasalized: false,
        tone: "3",
        tone_value: "31",
        hps_ext: "zhye3",
    },
    ParseCase {
        input: "jyn1",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "j",
        medial: "",
        nucleus: "y",
        coda: "n",
        nasalized: false,
        tone: "1",
        tone_value: "44",
        hps_ext: "jyn1",
    },
    ParseCase {
        input: "zhaen1",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "zh",
        medial: "",
        nucleus: "ae",
        coda: "n",
        nasalized: false,
        tone: "1",
        tone_value: "44",
        hps_ext: "zhaen1",
    },
    ParseCase {
        input: "goeng3",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "g",
        medial: "",
        nucleus: "oe",
        coda: "ng",
        nasalized: false,
        tone: "3",
        tone_value: "31",
        hps_ext: "goeng3",
    },
    ParseCase {
        input: "gha2",
        scheme: "hps_ext",
        dialect: "huiyang",
        onset: "gh",
        medial: "",
        nucleus: "a",
        coda: "",
        nasalized: false,
        tone: "2",
        tone_value: "11",
        hps_ext: "gha2",
    },
    ParseCase {
        input: "njin2",
        scheme: "hps_ext",
        dialect: "mcp:1860新安",
        onset: "nj",
        medial: "",
        nucleus: "i",
        coda: "n",
        nasalized: false,
        tone: "2",
        tone_value: "",
        hps_ext: "njin2",
    },
];

#[test]
fn phon_parse_vectors_all_match() {
    assert_eq!(PARSE_CASES.len(), 20);
    for case in PARSE_CASES {
        let syllable = parse_syllable(case.input, case.scheme, case.dialect)
            .unwrap_or_else(|error| panic!("{}: {}", case.input, error));
        assert_eq!(syllable.onset, case.onset, "onset for {}", case.input);
        assert_eq!(syllable.medial, case.medial, "medial for {}", case.input);
        assert_eq!(syllable.nucleus, case.nucleus, "nucleus for {}", case.input);
        assert_eq!(syllable.coda, case.coda, "coda for {}", case.input);
        assert_eq!(
            syllable.nasalized, case.nasalized,
            "nasalized for {}",
            case.input
        );
        assert_eq!(syllable.tone, case.tone, "tone for {}", case.input);
        assert_eq!(
            syllable.tone_value, case.tone_value,
            "tone_value for {}",
            case.input
        );
        assert_eq!(
            syllable.hps_ext(),
            case.hps_ext,
            "hps_ext for {}",
            case.input
        );
    }
}

struct ConvertCase {
    input: &'static str,
    src: &'static str,
    dst: &'static str,
    dialect: &'static str,
    expected: &'static str,
}

const CONVERT_CASES: &[ConvertCase] = &[
    ConvertCase {
        input: "tien1 ngin2 eu1",
        src: "hps_ext",
        dst: "ipa",
        dialect: "huiyang",
        expected: "tʰien1 ŋin2 eu1",
    },
    ConvertCase {
        input: "tien1 ngin2 eu1",
        src: "hps_ext",
        dst: "ipa_value",
        dialect: "huiyang",
        expected: "tʰien⁴⁴ ŋin¹¹ eu⁴⁴",
    },
    ConvertCase {
        input: "tien1 ngin2 eu1",
        src: "hps_ext",
        dst: "ipa_chao",
        dialect: "huiyang",
        expected: "tʰien˦˦ ŋin˩˩ eu˦˦",
    },
    ConvertCase {
        input: "ziim1 ngin2",
        src: "hps_ext",
        dst: "ipa",
        dialect: "meixian",
        expected: "tsəm1 ŋin2",
    },
    ConvertCase {
        input: "ziim1 ngin2",
        src: "hps_ext",
        dst: "ipa_value",
        dialect: "meixian",
        expected: "tsəm⁴⁴ ŋin¹¹",
    },
    ConvertCase {
        input: "ziim1 ngin2",
        src: "hps_ext",
        dst: "ipa_chao",
        dialect: "meixian",
        expected: "tsəm˦˦ ŋin˩˩",
    },
    ConvertCase {
        input: "ziim1 ngin2",
        src: "hps_ext",
        dst: "gd",
        dialect: "meixian",
        expected: "zem1 ngin2",
    },
    ConvertCase {
        input: "zem1 ngin2",
        src: "gd",
        dst: "hps_ext",
        dialect: "meixian",
        expected: "ziim1 ngin2",
    },
    ConvertCase {
        input: "ngit5 teu2 ngiet6 gong1 sia4",
        src: "hkilang",
        dst: "hps_ext",
        dialect: "hongkong-newterritories",
        expected: "ngid7 teu2 ngied8 gong1 sia5",
    },
    ConvertCase {
        input: "ngid7 teu2 ngied8 gong1 sia5",
        src: "hps_ext",
        dst: "hkilang",
        dialect: "hongkong-newterritories",
        expected: "ngit5 teu2 ngiet6 gong1 sia4",
    },
    ConvertCase {
        input: "yid5 yiu1 ya2 yen1 yung4 iu1",
        src: "hkilang",
        dst: "hps_ext",
        dialect: "hongkong-newterritories",
        expected: "id7 iu1 ia2 ien1 iung5 'iu1",
    },
    ConvertCase {
        input: "id7 iu1 ia2 ien1 iung5 'iu1",
        src: "hps_ext",
        dst: "hkilang",
        dialect: "hongkong-newterritories",
        expected: "yit5 yiu1 ya2 yen1 yung4 iu1",
    },
    ConvertCase {
        input: "o1 oo1 chii2 leu2",
        src: "hps_ext",
        dst: "ipa",
        dialect: "changting",
        expected: "o1 ɔ1 tʃʰɨ2 ləɯ2",
    },
    ConvertCase {
        input: "zhii1",
        src: "hps_ext",
        dst: "ipa",
        dialect: "xingning",
        expected: "tʂʅ1",
    },
    ConvertCase {
        input: "gung1 xe1 v3",
        src: "hps_ext",
        dst: "ipa",
        dialect: "dabu-baihou",
        expected: "koŋ1 çe1 v̩3",
    },
    ConvertCase {
        input: "zhu1",
        src: "hps_ext",
        dst: "ipa",
        dialect: "wuhua",
        expected: "tʃu1",
    },
    ConvertCase {
        input: "tɕiʔ7 ɬam1 tʃye3 ʝa2 ʔiu1 hiũʔ7 ɣa2 tɕyn1",
        src: "ipa",
        dst: "hps_ext",
        dialect: "huiyang",
        expected: "jih7 slam1 zhye3 ra2 'iu1 hiunnh7 gha2 jyn1",
    },
    ConvertCase {
        input: "jih7 slam1 zhye3 ra2 'iu1 hiunnh7 gha2 jyn1",
        src: "hps_ext",
        dst: "ipa",
        dialect: "huiyang",
        expected: "tɕiʔ7 ɬam1 tʃye3 ʝa2 ʔiu1 hiũʔ7 ɣa2 tɕyn1",
    },
    ConvertCase {
        input: "ngai2 he5 hag7 ga1 ngin2",
        src: "hps_ext",
        dst: "hps_diacritic",
        dialect: "mcp:臺灣四縣腔",
        expected: "ngaiˇ he hagˋ gaˊ nginˇ",
    },
    ConvertCase {
        input: "ngaiˇ he hagˋ gaˊ nginˇ",
        src: "hps_diacritic",
        dst: "hps_ext",
        dialect: "mcp:臺灣四縣腔",
        expected: "ngai2 he5 hag7 ga1 ngin2",
    },
    ConvertCase {
        input: "ngai2 he5 hag7 ga1 ngin2",
        src: "hps_ext",
        dst: "hps_diacritic",
        dialect: "mcp:臺灣海陸腔",
        expected: "ngai heˇ hag gaˋ ngin",
    },
];

#[test]
fn phon_convert_vectors_all_match() {
    assert_eq!(CONVERT_CASES.len(), 21);
    for case in CONVERT_CASES {
        let actual = convert(case.input, case.src, case.dst, case.dialect)
            .unwrap_or_else(|error| panic!("{}: {}", case.input, error));
        assert_eq!(
            actual, case.expected,
            "{} -> {} ({})",
            case.input, case.dst, case.dialect
        );
    }
}

struct SandhiCase {
    input: &'static str,
    dialect: &'static str,
    chars: &'static str,
    profile: &'static str,
    expected_hps_ext: &'static str,
    expected_tone_values: &'static [&'static str],
    rules: &'static [&'static str],
}

const SANDHI_CASES: &[SandhiCase] = &[
    SandhiCase {
        input: "tian1 tan2",
        dialect: "meixian",
        chars: "天壇",
        profile: "standard",
        expected_hps_ext: "tian1 tan2",
        expected_tone_values: &["45", "11"],
        rules: &["meixian:yinping_44_to_45_before_low_onset"],
    },
    SandhiCase {
        input: "tian1 ziang3",
        dialect: "meixian",
        chars: "天井",
        profile: "standard",
        expected_hps_ext: "tian1 ziang3",
        expected_tone_values: &["45", "31"],
        rules: &["meixian:yinping_44_to_45_before_low_onset"],
    },
    SandhiCase {
        input: "guan5 cun1",
        dialect: "meixian",
        chars: "貫穿",
        profile: "traditional",
        expected_hps_ext: "guan5 cun1",
        expected_tone_values: &["55", "44"],
        rules: &["meixian:qusheng_52_to_55_before_high_onset"],
    },
    SandhiCase {
        input: "pag8 sied7 sied7 li3",
        dialect: "wuhua",
        chars: "白雪雪哩",
        profile: "standard",
        expected_hps_ext: "pag8 sied7 sied7 di1",
        expected_tone_values: &["5", "1", "1", "55"],
        rules: &["wuhua:li_assim_d_to_d+wuhua:li_tone_3_to_1_redup"],
    },
    SandhiCase {
        input: "xiong1 xiong1 li3",
        dialect: "wuhua",
        chars: "香香哩",
        profile: "standard",
        expected_hps_ext: "xiong1 xiong1 ngi1",
        expected_tone_values: &["55", "55", "55"],
        rules: &["wuhua:li_assim_ng_to_ng+wuhua:li_tone_3_to_1_redup"],
    },
    SandhiCase {
        input: "tiem2 tiem2 li3",
        dialect: "wuhua",
        chars: "甜甜哩",
        profile: "standard",
        expected_hps_ext: "tiem2 tiem2 mi1",
        expected_tone_values: &["35", "35", "55"],
        rules: &["wuhua:li_assim_m_to_m+wuhua:li_tone_3_to_1_redup"],
    },
    SandhiCase {
        input: "hau3 shii3",
        dialect: "changting",
        chars: "好使",
        profile: "standard",
        expected_hps_ext: "hau2 shii3",
        expected_tone_values: &["24", "42"],
        rules: &["changting:shang_3_to_2_before_shang"],
    },
    SandhiCase {
        input: "da3 gi5",
        dialect: "changting",
        chars: "打記",
        profile: "rao",
        expected_hps_ext: "da3 gi5",
        expected_tone_values: &["42", "54"],
        rules: &[],
    },
    SandhiCase {
        input: "san1 go1",
        dialect: "mcp:臺灣四縣腔",
        chars: "山歌",
        profile: "standard",
        expected_hps_ext: "san2 go1",
        expected_tone_values: &["11", "24"],
        rules: &["sixian:yinping_1_to_2_before_1_2_7"],
    },
    SandhiCase {
        input: "san1 hau3",
        dialect: "mcp:臺灣四縣腔",
        chars: "山好",
        profile: "standard",
        expected_hps_ext: "san1 hau3",
        expected_tone_values: &["24", "31"],
        rules: &[],
    },
    SandhiCase {
        input: "hau3 siid8 fan5",
        dialect: "mcp:臺灣海陸腔",
        chars: "好食飯",
        profile: "standard",
        expected_hps_ext: "hau6 siid7 fan5",
        expected_tone_values: &["33", "5", "11"],
        rules: &[
            "hailu:shang_3_to_6_nonfinal",
            "hailu:yangru_8_to_7_nonfinal",
        ],
    },
    SandhiCase {
        input: "rhid7 ha5",
        dialect: "dabu-baihou",
        chars: "一下",
        profile: "standard",
        expected_hps_ext: "rhid7 ha5",
        expected_tone_values: &["21", "51"],
        rules: &[],
    },
    SandhiCase {
        input: "gim1 ngid7",
        dialect: "huiyang",
        chars: "今日",
        profile: "standard",
        expected_hps_ext: "gim1 ngid7",
        expected_tone_values: &["44", "1"],
        rules: &[],
    },
];

#[test]
fn sandhi_vectors_all_match() {
    assert_eq!(SANDHI_CASES.len(), 13);
    for case in SANDHI_CASES {
        let result = apply_sandhi(
            case.input,
            case.dialect,
            Some(case.chars),
            case.profile,
            "hps_ext",
        )
        .unwrap_or_else(|error| panic!("{}: {}", case.input, error));

        assert_eq!(
            result.hps_ext(),
            case.expected_hps_ext,
            "hps_ext for {}",
            case.input
        );

        let tone_values: Vec<&str> = result
            .syllables
            .iter()
            .map(|syllable| syllable.tone_value.as_str())
            .collect();
        assert_eq!(
            tone_values.as_slice(),
            case.expected_tone_values,
            "tone values for {}",
            case.input
        );

        let rules: Vec<&str> = result
            .changes
            .iter()
            .map(|change| change.rule.as_str())
            .collect();
        assert_eq!(rules.as_slice(), case.rules, "rules for {}", case.input);
    }
}

#[test]
fn dialect_registry_has_229_varieties_and_851_aliases() {
    let dialects = list_dialects();
    assert_eq!(dialects.len(), 229);
    assert_eq!(alias_count(), 851);

    let alias_total: usize = dialects.iter().map(|dialect| dialect.aliases.len()).sum();
    assert_eq!(alias_total, 851);

    let standard = dialects
        .iter()
        .filter(|dialect| dialect.tier == "standard")
        .count();
    let core = dialects
        .iter()
        .filter(|dialect| dialect.tier == "core")
        .count();
    let mcpdict = dialects
        .iter()
        .filter(|dialect| dialect.tier == "mcpdict")
        .count();
    assert_eq!(standard, 1);
    assert_eq!(core, 10);
    assert_eq!(mcpdict, 218);
}

#[test]
fn dialect_lookup_resolves_slugs_names_and_aliases() {
    assert_eq!(get_dialect("huiyang").unwrap().slug, "huiyang");
    assert_eq!(get_dialect("").unwrap().slug, "huiyang");
    assert_eq!(get_dialect("HUIYANG").unwrap().slug, "huiyang");
    assert_eq!(get_dialect("標準惠陽").unwrap().slug, "huiyang");
    assert_eq!(get_dialect("sixian").unwrap().slug, "mcp:臺灣四縣腔");
    assert_eq!(
        get_dialect("mcp:臺灣海陸腔").unwrap().slug,
        "mcp:臺灣海陸腔"
    );
    assert_eq!(get_dialect("梅縣話").unwrap().slug, "meixian");
    assert!(get_dialect("definitely-not-a-dialect").is_err());
}

#[test]
fn dialect_tone_lookups_are_exact() {
    let huiyang = get_dialect("huiyang").unwrap();
    assert_eq!(huiyang.tone_value_for("1"), "44");
    assert_eq!(huiyang.tone_value_for("5"), "53");
    assert_eq!(huiyang.tone_class_for_value("53"), "5");
    assert_eq!(huiyang.tone_class_for_value(""), "");

    let changting = get_dialect("changting").unwrap();
    assert_eq!(changting.tone_value_for("6"), "21");
    assert_eq!(changting.tone_value_for("8"), "");

    let sixian = get_dialect("mcp:臺灣四縣腔").unwrap();
    assert_eq!(sixian.tone_value_for("1"), "24");
    assert_eq!(sixian.name_trad, "臺灣四縣腔");
}

#[test]
fn syllable_sequence_splits_whitespace_and_hyphens() {
    let syllables = parse_syllables("id7-ha5  siid8\tfan5", "hps_ext", "meixian").unwrap();
    let rendered: Vec<String> = syllables
        .iter()
        .map(|syllable| syllable.hps_ext())
        .collect();
    assert_eq!(rendered.join(" "), "id7 ha5 siid8 fan5");
}

#[test]
fn validation_reports_clean_and_warning_cases() {
    let ok = validate_syllable("ngin2", "hps_ext", Some("meixian"));
    assert!(ok.valid);
    assert!(ok.errors.is_empty());
    assert!(ok.warnings.is_empty());
    assert_eq!(ok.syllable.unwrap().hps_ext(), "ngin2");

    let checked_warning = validate_syllable("ged3", "hps_ext", Some("hk"));
    assert!(checked_warning.valid);
    assert!(checked_warning
        .warnings
        .iter()
        .any(|warning| warning.contains("Checked coda")));

    let inventory_warning = validate_syllable("ngin6", "hps_ext", Some("meixian"));
    assert!(inventory_warning.valid);
    assert!(inventory_warning
        .warnings
        .iter()
        .any(|warning| warning.contains("tone inventory")));

    let bad = validate_syllable("", "hps_ext", Some("meixian"));
    assert!(!bad.valid);
    assert!(bad.syllable.is_none());
    assert!(!bad.errors.is_empty());
}

#[test]
fn invalid_scheme_and_profile_are_errors() {
    assert!(parse_syllable("ngin2", "not-a-scheme", "huiyang").is_err());
    assert!(apply_sandhi(
        "tian1 tan2",
        "meixian",
        Some("天壇"),
        "not-a-profile",
        "hps_ext"
    )
    .is_err());
}

#[test]
fn precomposed_ipa_normalization_matches_reference() {
    // Nasalized precomposed vowels become `-nn` rimes.
    for (input, expected) in [
        ("ã2", "ann2"),
        ("ẽ2", "enn2"),
        ("ĩ2", "inn2"),
        ("õ2", "onn2"),
        ("ũ2", "unn2"),
        ("ỹ2", "ynn2"),
        ("ṽ8", "vnn8"),
    ] {
        assert_eq!(
            parse_syllable(input, "ipa", "huiyang").unwrap().hps_ext(),
            expected,
            "nasalized precomposed vowel {input}"
        );
    }

    // Non-nasal combining marks are parsed through their base segment.
    for (input, expected) in [
        ("ų2", "u2"),
        ("ơ2", "o2"),
        ("ư2", "u2"),
        ("ǖ2", "u2"),
        ("ṁ2", "m2"),
        ("ǎ3", "a3"),
    ] {
        assert_eq!(
            parse_syllable(input, "ipa", "huiyang").unwrap().hps_ext(),
            expected,
            "precomposed vowel {input}"
        );
    }

    // A consonant with a combining mark is not mistaken for a syllabic nasal.
    for input in ["ń", "ņ", "ň"] {
        assert!(
            parse_syllable(input, "ipa", "huiyang").is_err(),
            "{input} must not parse as a syllabic consonant"
        );
    }
}
