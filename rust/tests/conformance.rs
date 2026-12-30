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
    hpp: &'static str,
}

const PARSE_CASES: &[ParseCase] = &[
    ParseCase {
        input: "ziim1",
        scheme: "hpp",
        dialect: "meixian",
        onset: "z",
        medial: "",
        nucleus: "ii",
        coda: "m",
        nasalized: false,
        tone: "1",
        tone_value: "44",
        hpp: "ziim1",
    },
    ParseCase {
        input: "tien1",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "t",
        medial: "i",
        nucleus: "e",
        coda: "n",
        nasalized: false,
        tone: "1",
        tone_value: "44",
        hpp: "tien1",
    },
    ParseCase {
        input: "ngin2",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "ng",
        medial: "",
        nucleus: "i",
        coda: "n",
        nasalized: false,
        tone: "2",
        tone_value: "11",
        hpp: "ngin2",
    },
    ParseCase {
        input: "eu1",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "",
        medial: "",
        nucleus: "e",
        coda: "u",
        nasalized: false,
        tone: "1",
        tone_value: "44",
        hpp: "eu1",
    },
    ParseCase {
        input: "m2",
        scheme: "hpp",
        dialect: "meixian",
        onset: "",
        medial: "",
        nucleus: "m",
        coda: "",
        nasalized: false,
        tone: "2",
        tone_value: "11",
        hpp: "m2",
    },
    ParseCase {
        input: "ng3",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "",
        medial: "",
        nucleus: "ng",
        coda: "",
        nasalized: false,
        tone: "3",
        tone_value: "31",
        hpp: "ng3",
    },
    ParseCase {
        input: "v3",
        scheme: "hpp",
        dialect: "dabu-baihou",
        onset: "",
        medial: "",
        nucleus: "v",
        coda: "",
        nasalized: false,
        tone: "3",
        tone_value: "31",
        hpp: "v3",
    },
    ParseCase {
        input: "tiann1",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "t",
        medial: "i",
        nucleus: "a",
        coda: "",
        nasalized: true,
        tone: "1",
        tone_value: "44",
        hpp: "tiann1",
    },
    ParseCase {
        input: "hiunnh7",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "h",
        medial: "i",
        nucleus: "u",
        coda: "h",
        nasalized: true,
        tone: "7",
        tone_value: "1",
        hpp: "hiunnh7",
    },
    ParseCase {
        input: "jih7",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "j",
        medial: "",
        nucleus: "i",
        coda: "h",
        nasalized: false,
        tone: "7",
        tone_value: "1",
        hpp: "jih7",
    },
    ParseCase {
        input: "slam1",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "sl",
        medial: "",
        nucleus: "a",
        coda: "m",
        nasalized: false,
        tone: "1",
        tone_value: "44",
        hpp: "slam1",
    },
    ParseCase {
        input: "ra2",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "r",
        medial: "",
        nucleus: "a",
        coda: "",
        nasalized: false,
        tone: "2",
        tone_value: "11",
        hpp: "ra2",
    },
    ParseCase {
        input: "'iu1",
        scheme: "hpp",
        dialect: "hongkong-newterritories",
        onset: "'",
        medial: "i",
        nucleus: "u",
        coda: "",
        nasalized: false,
        tone: "1",
        tone_value: "",
        hpp: "'iu1",
    },
    ParseCase {
        input: "id7",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "",
        medial: "",
        nucleus: "i",
        coda: "d",
        nasalized: false,
        tone: "7",
        tone_value: "1",
        hpp: "id7",
    },
    ParseCase {
        input: "zhye3",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "zh",
        medial: "y",
        nucleus: "e",
        coda: "",
        nasalized: false,
        tone: "3",
        tone_value: "31",
        hpp: "zhye3",
    },
    ParseCase {
        input: "jyn1",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "j",
        medial: "",
        nucleus: "y",
        coda: "n",
        nasalized: false,
        tone: "1",
        tone_value: "44",
        hpp: "jyn1",
    },
    ParseCase {
        input: "zhaen1",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "zh",
        medial: "",
        nucleus: "ae",
        coda: "n",
        nasalized: false,
        tone: "1",
        tone_value: "44",
        hpp: "zhaen1",
    },
    ParseCase {
        input: "goeng3",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "g",
        medial: "",
        nucleus: "oe",
        coda: "ng",
        nasalized: false,
        tone: "3",
        tone_value: "31",
        hpp: "goeng3",
    },
    ParseCase {
        input: "gha2",
        scheme: "hpp",
        dialect: "huiyang",
        onset: "gh",
        medial: "",
        nucleus: "a",
        coda: "",
        nasalized: false,
        tone: "2",
        tone_value: "11",
        hpp: "gha2",
    },
    ParseCase {
        input: "njin2",
        scheme: "hpp",
        dialect: "mcp:1860新安",
        onset: "nj",
        medial: "",
        nucleus: "i",
        coda: "n",
        nasalized: false,
        tone: "2",
        tone_value: "",
        hpp: "njin2",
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
        assert_eq!(syllable.hpp(), case.hpp, "hpp for {}", case.input);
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
        src: "hpp",
        dst: "ipa",
        dialect: "huiyang",
        expected: "tʰien1 ŋin2 eu1",
    },
    ConvertCase {
        input: "tien1 ngin2 eu1",
        src: "hpp",
        dst: "ipa_value",
        dialect: "huiyang",
        expected: "tʰien⁴⁴ ŋin¹¹ eu⁴⁴",
    },
    ConvertCase {
        input: "tien1 ngin2 eu1",
        src: "hpp",
        dst: "ipa_chao",
        dialect: "huiyang",
        expected: "tʰien˦˦ ŋin˩˩ eu˦˦",
    },
    ConvertCase {
        input: "ziim1 ngin2",
        src: "hpp",
        dst: "ipa",
        dialect: "meixian",
        expected: "tsəm1 ŋin2",
    },
    ConvertCase {
        input: "ziim1 ngin2",
        src: "hpp",
        dst: "ipa_value",
        dialect: "meixian",
        expected: "tsəm⁴⁴ ŋin¹¹",
    },
    ConvertCase {
        input: "ziim1 ngin2",
        src: "hpp",
        dst: "ipa_chao",
        dialect: "meixian",
        expected: "tsəm˦˦ ŋin˩˩",
    },
    ConvertCase {
        input: "ziim1 ngin2",
        src: "hpp",
        dst: "gd",
        dialect: "meixian",
        expected: "zem1 ngin2",
    },
    ConvertCase {
        input: "zem1 ngin2",
        src: "gd",
        dst: "hpp",
        dialect: "meixian",
        expected: "ziim1 ngin2",
    },
    ConvertCase {
        input: "ngit5 teu2 ngiet6 gong1 sia4",
        src: "hkilang",
        dst: "hpp",
        dialect: "hongkong-newterritories",
        expected: "ngid7 teu2 ngied8 gong1 sia5",
    },
    ConvertCase {
        input: "ng\u{012D}t t\u{0113}u ngi\u{00E8}t g\u{00F3}ng si\u{00E0}",
        src: "hkilang",
        dst: "hpp",
        dialect: "hongkong-newterritories",
        expected: "ngid7 teu2 ngied8 gong1 sia5",
    },
    ConvertCase {
        input: "ngid7 teu2 ngied8 gong1 sia5",
        src: "hpp",
        dst: "hkilang",
        dialect: "hongkong-newterritories",
        expected: "ng\u{012D}t t\u{0113}u ngi\u{00E8}t g\u{00F3}ng si\u{00E0}",
    },
    ConvertCase {
        input: "ngid7 teu2 ngied8 gong1 sia5",
        src: "hpp",
        dst: "hkilang_numeric",
        dialect: "hongkong-newterritories",
        expected: "ngit5 teu2 ngiet6 gong1 sia4",
    },
    ConvertCase {
        input: "yid5 yiu1 ya2 yen1 yung4 iu1",
        src: "hkilang",
        dst: "hpp",
        dialect: "hongkong-newterritories",
        expected: "id7 iu1 ia2 ien1 iung5 'iu1",
    },
    ConvertCase {
        input: "y\u{012D}t y\u{00ED}u y\u{0101} y\u{00E9}n y\u{00F9}ng \u{00ED}u",
        src: "hkilang",
        dst: "hpp",
        dialect: "hongkong-newterritories",
        expected: "id7 iu1 ia2 ien1 iung5 'iu1",
    },
    ConvertCase {
        input: "id7 iu1 ia2 ien1 iung5 'iu1",
        src: "hpp",
        dst: "hkilang",
        dialect: "hongkong-newterritories",
        expected: "y\u{012D}t y\u{00ED}u y\u{0101} y\u{00E9}n y\u{00F9}ng \u{00ED}u",
    },
    ConvertCase {
        input: "id7 iu1 ia2 ien1 iung5 'iu1",
        src: "hpp",
        dst: "hkilang_numeric",
        dialect: "hongkong-newterritories",
        expected: "yit5 yiu1 ya2 yen1 yung4 iu1",
    },
    ConvertCase {
        input: "siu3 sui3 ngiun2 giung1 kiud7 ngiug8 m1 m2 ng2 ng3",
        src: "hpp",
        dst: "hkilang",
        dialect: "hongkong-newterritories",
        expected: "s\u{012D}u s\u{016D}i ngi\u{016B}n gi\u{00FA}ng ki\u{016D}t ngi\u{00F9}k \u{1E3F} m\u{0304} n\u{0304}g n\u{0306}g",
    },
    ConvertCase {
        input: "s\u{012D}u s\u{016D}i ngi\u{016B}n gi\u{00FA}ng ki\u{016D}t ngi\u{00F9}k \u{1E3F} m\u{0304} n\u{0304}g n\u{0306}g",
        src: "hkilang",
        dst: "hpp",
        dialect: "hongkong-newterritories",
        expected: "siu3 sui3 ngiun2 giung1 kiud7 ngiug8 m1 m2 ng2 ng3",
    },
    ConvertCase {
        input: "o1 oo1 chii2 leu2",
        src: "hpp",
        dst: "ipa",
        dialect: "changting",
        expected: "o1 ɔ1 tʃʰɨ2 ləɯ2",
    },
    ConvertCase {
        input: "zhii1",
        src: "hpp",
        dst: "ipa",
        dialect: "xingning",
        expected: "tʂʅ1",
    },
    ConvertCase {
        input: "gung1 xe1 v3",
        src: "hpp",
        dst: "ipa",
        dialect: "dabu-baihou",
        expected: "koŋ1 çe1 v̩3",
    },
    ConvertCase {
        input: "zhu1",
        src: "hpp",
        dst: "ipa",
        dialect: "wuhua",
        expected: "tʃu1",
    },
    ConvertCase {
        input: "tɕiʔ7 ɬam1 tʃye3 ʝa2 ʔiu1 hiũʔ7 ɣa2 tɕyn1",
        src: "ipa",
        dst: "hpp",
        dialect: "huiyang",
        expected: "jih7 slam1 zhye3 ra2 'iu1 hiunnh7 gha2 jyn1",
    },
    ConvertCase {
        input: "jih7 slam1 zhye3 ra2 'iu1 hiunnh7 gha2 jyn1",
        src: "hpp",
        dst: "ipa",
        dialect: "huiyang",
        expected: "tɕiʔ7 ɬam1 tʃye3 ʝa2 ʔiu1 hiũʔ7 ɣa2 tɕyn1",
    },
    ConvertCase {
        input: "ngai2 he5 hag7 ga1 ngin2",
        src: "hpp",
        dst: "hpp_diacritic",
        dialect: "tw-sixian",
        expected: "ngaiˇ he hagˋ gaˊ nginˇ",
    },
    ConvertCase {
        input: "ngaiˇ he hagˋ gaˊ nginˇ",
        src: "hpp_diacritic",
        dst: "hpp",
        dialect: "tw-sixian",
        expected: "ngai2 he5 hag7 ga1 ngin2",
    },
    ConvertCase {
        input: "ngai2 he5 hag7 ga1 ngin2",
        src: "hpp",
        dst: "hpp_diacritic",
        dialect: "tw-hailu",
        expected: "ngai heˇ hag gaˋ ngin",
    },
];

#[test]
fn phon_convert_vectors_all_match() {
    assert_eq!(CONVERT_CASES.len(), 27);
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
    expected_hpp: &'static str,
    expected_tone_values: &'static [&'static str],
    rules: &'static [&'static str],
}

const SANDHI_CASES: &[SandhiCase] = &[
    SandhiCase {
        input: "tian1 tan2",
        dialect: "meixian",
        chars: "天壇",
        profile: "standard",
        expected_hpp: "tian1 tan2",
        expected_tone_values: &["45", "11"],
        rules: &["meixian:yinping_44_to_45_before_low_onset"],
    },
    SandhiCase {
        input: "tian1 ziang3",
        dialect: "meixian",
        chars: "天井",
        profile: "standard",
        expected_hpp: "tian1 ziang3",
        expected_tone_values: &["45", "31"],
        rules: &["meixian:yinping_44_to_45_before_low_onset"],
    },
    SandhiCase {
        input: "guan5 cun1",
        dialect: "meixian",
        chars: "貫穿",
        profile: "traditional",
        expected_hpp: "guan5 cun1",
        expected_tone_values: &["55", "44"],
        rules: &["meixian:qusheng_52_to_55_before_high_onset"],
    },
    SandhiCase {
        input: "pag8 sied7 sied7 li3",
        dialect: "wuhua",
        chars: "白雪雪哩",
        profile: "standard",
        expected_hpp: "pag8 sied7 sied7 di1",
        expected_tone_values: &["5", "1", "1", "55"],
        rules: &["wuhua:li_assim_d_to_d+wuhua:li_tone_3_to_1_redup"],
    },
    SandhiCase {
        input: "xiong1 xiong1 li3",
        dialect: "wuhua",
        chars: "香香哩",
        profile: "standard",
        expected_hpp: "xiong1 xiong1 ngi1",
        expected_tone_values: &["55", "55", "55"],
        rules: &["wuhua:li_assim_ng_to_ng+wuhua:li_tone_3_to_1_redup"],
    },
    SandhiCase {
        input: "tiem2 tiem2 li3",
        dialect: "wuhua",
        chars: "甜甜哩",
        profile: "standard",
        expected_hpp: "tiem2 tiem2 mi1",
        expected_tone_values: &["35", "35", "55"],
        rules: &["wuhua:li_assim_m_to_m+wuhua:li_tone_3_to_1_redup"],
    },
    SandhiCase {
        input: "hau3 shii3",
        dialect: "changting",
        chars: "好使",
        profile: "standard",
        expected_hpp: "hau2 shii3",
        expected_tone_values: &["24", "42"],
        rules: &["changting:shang_3_to_2_before_shang"],
    },
    SandhiCase {
        input: "da3 gi5",
        dialect: "changting",
        chars: "打記",
        profile: "rao",
        expected_hpp: "da3 gi5",
        expected_tone_values: &["42", "54"],
        rules: &[],
    },
    SandhiCase {
        input: "san1 go1",
        dialect: "tw-sixian",
        chars: "山歌",
        profile: "standard",
        expected_hpp: "san2 go1",
        expected_tone_values: &["11", "24"],
        rules: &["sixian:yinping_1_to_2_before_1_2_7"],
    },
    SandhiCase {
        input: "san1 hau3",
        dialect: "tw-sixian",
        chars: "山好",
        profile: "standard",
        expected_hpp: "san1 hau3",
        expected_tone_values: &["24", "31"],
        rules: &[],
    },
    SandhiCase {
        input: "hau3 siid8 fan5",
        dialect: "tw-hailu",
        chars: "好食飯",
        profile: "standard",
        expected_hpp: "hau6 siid7 fan5",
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
        expected_hpp: "rhid7 ha5",
        expected_tone_values: &["21", "51"],
        rules: &[],
    },
    SandhiCase {
        input: "gim1 ngid7",
        dialect: "huiyang",
        chars: "今日",
        profile: "standard",
        expected_hpp: "gim1 ngid7",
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
            "hpp",
        )
        .unwrap_or_else(|error| panic!("{}: {}", case.input, error));

        assert_eq!(result.hpp(), case.expected_hpp, "hpp for {}", case.input);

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
fn dialect_registry_has_229_varieties_and_871_aliases() {
    let dialects = list_dialects();
    assert_eq!(dialects.len(), 229);
    assert_eq!(alias_count(), 871);

    let alias_total: usize = dialects.iter().map(|dialect| dialect.aliases.len()).sum();
    assert_eq!(alias_total, 871);

    let standard = dialects
        .iter()
        .filter(|dialect| dialect.tier == "standard")
        .count();
    let core = dialects
        .iter()
        .filter(|dialect| dialect.tier == "core")
        .count();
    let taiwan = dialects
        .iter()
        .filter(|dialect| dialect.tier == "taiwan")
        .count();
    let mcpdict = dialects
        .iter()
        .filter(|dialect| dialect.tier == "mcpdict")
        .count();
    assert_eq!(standard, 1);
    assert_eq!(core, 10);
    assert_eq!(taiwan, 6);
    assert_eq!(mcpdict, 212);
}

#[test]
fn dialect_lookup_resolves_slugs_names_and_aliases() {
    assert_eq!(get_dialect("huiyang").unwrap().slug, "huiyang");
    assert_eq!(get_dialect("").unwrap().slug, "huiyang");
    assert_eq!(get_dialect("HUIYANG").unwrap().slug, "huiyang");
    assert_eq!(get_dialect("標準惠陽").unwrap().slug, "huiyang");
    assert_eq!(get_dialect("sixian").unwrap().slug, "tw-sixian");
    assert_eq!(get_dialect("mcp:臺灣四縣腔").unwrap().slug, "tw-sixian");
    assert_eq!(get_dialect("tw-dabu").unwrap().slug, "tw-dabu");
    assert_eq!(get_dialect("臺灣大埔腔").unwrap().slug, "tw-dabu");
    assert_eq!(get_dialect("臺中東勢").unwrap().slug, "tw-dabu");
    assert_eq!(get_dialect("mcp:臺灣海陸腔").unwrap().slug, "tw-hailu");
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

    let sixian = get_dialect("tw-sixian").unwrap();
    assert_eq!(sixian.tone_value_for("1"), "24");
    assert_eq!(sixian.name_trad, "臺灣四縣腔");
}

#[test]
fn syllable_sequence_splits_whitespace_and_hyphens() {
    let syllables = parse_syllables("id7-ha5  siid8\tfan5", "hpp", "meixian").unwrap();
    let rendered: Vec<String> = syllables.iter().map(|syllable| syllable.hpp()).collect();
    assert_eq!(rendered.join(" "), "id7 ha5 siid8 fan5");
}

#[test]
fn validation_reports_clean_and_warning_cases() {
    let ok = validate_syllable("ngin2", "hpp", Some("meixian"));
    assert!(ok.valid);
    assert!(ok.errors.is_empty());
    assert!(ok.warnings.is_empty());
    assert_eq!(ok.syllable.unwrap().hpp(), "ngin2");

    let checked_warning = validate_syllable("ged3", "hpp", Some("hk"));
    assert!(checked_warning.valid);
    assert!(checked_warning
        .warnings
        .iter()
        .any(|warning| warning.contains("Checked coda")));

    let inventory_warning = validate_syllable("ngin6", "hpp", Some("meixian"));
    assert!(inventory_warning.valid);
    assert!(inventory_warning
        .warnings
        .iter()
        .any(|warning| warning.contains("tone inventory")));

    let bad = validate_syllable("", "hpp", Some("meixian"));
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
        "hpp"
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
            parse_syllable(input, "ipa", "huiyang").unwrap().hpp(),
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
            parse_syllable(input, "ipa", "huiyang").unwrap().hpp(),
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

#[test]
fn taiwan_dabu_01_sandhi_and_chao_fallback_behavior() {
    let syl = parse_syllable("liu01", "hpp", "tw-dabu").unwrap();
    assert_eq!(syl.tone, "01");
    assert_eq!(syl.tone_value, "35");
    assert_eq!(syl.hpp(), "liu01");
    assert!(validate_syllable("liu01", "hpp", Some("tw-dabu"))
        .warnings
        .is_empty());
    let diac = convert("liu01 shu5", "hpp", "hpp_diacritic", "tw-dabu").unwrap();
    assert_eq!(diac, "liuˊ shuˋ");
    let roundtrip = convert("liuˊ shuˋ", "hpp_diacritic", "hpp", "tw-dabu").unwrap();
    assert_eq!(roundtrip, "liu01 shu5");
    let ipa_val = convert("liu01 shu5", "hpp", "ipa_value", "tw-dabu").unwrap();
    assert_eq!(ipa_val, "liu³⁵ ʃu⁵³");
    let ipa_back = convert("liu01 ʃu5", "ipa", "hpp", "tw-dabu").unwrap();
    assert_eq!(ipa_back, "liu01 shu5");

    let mx_sandhi = parse_syllable("sa1*", "hpp", "meixian").unwrap();
    assert_eq!(mx_sandhi.tone, "1*");
    assert_eq!(mx_sandhi.tone_value, "44");
    assert_eq!(mx_sandhi.reading_mark, "");
    assert_eq!(mx_sandhi.hpp(), "sa1*");
    assert!(validate_syllable("sa1*", "hpp", Some("meixian"))
        .warnings
        .is_empty());
    let mx_ipa = convert("sa1* zii3", "hpp", "ipa", "meixian").unwrap();
    assert_eq!(mx_ipa, "sa1* tsɿ3");
    let mx_back = convert("sa1* tsɿ3", "ipa", "hpp", "meixian").unwrap();
    assert_eq!(mx_back, "sa1* zii3");

    let sx_sandhi = parse_syllable("san1*2", "hpp", "tw-sixian").unwrap();
    assert_eq!(sx_sandhi.tone, "1*2");
    assert_eq!(sx_sandhi.tone_value, "11");
    assert_eq!(sx_sandhi.hpp(), "san1*2");
    assert!(validate_syllable("san1*2", "hpp", Some("tw-sixian"))
        .warnings
        .is_empty());
    let sx_val = convert("san1*2 go1", "hpp", "ipa_value", "tw-sixian").unwrap();
    assert_eq!(sx_val, "san¹¹ ko²⁴");
    let sx_diac = convert("san1*2 go1", "hpp", "hpp_diacritic", "tw-sixian").unwrap();
    assert_eq!(sx_diac, "sanˇ goˊ");

    assert!(!validate_syllable("liu1c", "hpp", Some("tw-dabu")).valid);

    let chao = parse_syllable("bi53", "hpp", "sixian").unwrap();
    assert_eq!(chao.tone, "");
    assert_eq!(chao.tone_value, "53");
    assert_eq!(chao.hpp(), "bi53");
    let chao_ipa = convert("eu3 bi53 xi3", "hpp", "ipa", "sixian").unwrap();
    assert_eq!(chao_ipa, "eu3 pi53 ɕi3");
}

#[test]
fn hkilang_diacritic_and_numeric_roundtrip() {
    let hk = "hongkong-newterritories";
    let yit = convert("id7", "hpp", "hkilang", hk).unwrap();
    assert_eq!(yit, "y\u{012D}t");
    assert_eq!(convert("y\u{01D0}t", "hkilang", "hpp", hk).unwrap(), "id7");
    assert_eq!(convert("s\u{01CE}", "hkilang", "hpp", hk).unwrap(), "sa3");
    assert_eq!(convert("sa1*2", "hpp", "hkilang", hk).unwrap(), "s\u{0101}");
    assert_eq!(
        convert(
            "Hi\u{00F3}ng-g\u{014F}ng H\u{0103}k-g\u{00E1}-v\u{00E0}",
            "hkilang",
            "hpp",
            hk
        )
        .unwrap(),
        "hiong1 gong3 hag7 ga1 va5"
    );
    assert_eq!(
        convert("ngit5 teu2 ngiet6 gong1 sia4", "hkilang_numeric", "hpp", hk).unwrap(),
        "ngid7 teu2 ngied8 gong1 sia5"
    );
    assert_eq!(
        convert("ngid7 teu2 ngied8 gong1 sia5", "hpp", "hkilang_numeric", hk).unwrap(),
        "ngit5 teu2 ngiet6 gong1 sia4"
    );
    assert_eq!(
        convert("ngid7 teu2", "hpp", "hkilang_diacritic", hk).unwrap(),
        convert("ngid7 teu2", "hpp", "hkilang", hk).unwrap()
    );
    assert_eq!(
        convert("ngid7 teu2", "hpp", "hkilang-diacritic", hk).unwrap(),
        convert("ngid7 teu2", "hpp", "hkilang", hk).unwrap()
    );
}
