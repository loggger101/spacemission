//! Compiles in which source this es_core was built from, as `es_core.SOURCE`.
//!
//! source_id.py works out the same sum in Python and says what it covers.  A
//! change to either is made in both; rust.yml holds the two together on every
//! file it tests.

use std::path::Path;
use std::{env, fs};

fn main() {
    let root = env::var("CARGO_MANIFEST_DIR").unwrap();
    let root = Path::new(&root);
    let mut names = ["Cargo.lock", "Cargo.toml", "build.rs", "pyproject.toml"].map(String::from).to_vec();
    for entry in fs::read_dir(root.join("src")).unwrap() {
        let entry = entry.unwrap();
        let name = entry.file_name().into_string().unwrap();
        assert!(
            entry.file_type().unwrap().is_file() && name.ends_with(".rs"),
            "src/{name}: only .rs files, and no folder, are part of the fingerprint"
        );
        names.push(format!("src/{name}"));
    }
    names.sort();
    let mut sum: u64 = 0xcbf2_9ce4_8422_2325; // FNV-1a
    for name in &names {
        let text = fs::read(root.join(name)).unwrap();
        let text = text.into_iter().filter(|byte| *byte != b'\r');
        for byte in name.bytes().chain([0]).chain(text).chain([0]) {
            sum = (sum ^ u64::from(byte)).wrapping_mul(0x0100_0000_01b3);
        }
        println!("cargo:rerun-if-changed={name}");
    }
    println!("cargo:rerun-if-changed=src");
    println!("cargo:rustc-env=ES_CORE_SOURCE={sum:016x}");
}
