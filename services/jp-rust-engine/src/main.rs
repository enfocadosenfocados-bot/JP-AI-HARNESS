use rayon::prelude::*;
use scraper::{Html, Selector};
use serde::Serialize;
use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};
use walkdir::WalkDir;

#[derive(Serialize)]
struct ScrapeItem {
    url: String,
    ok: bool,
    title: String,
    text: String,
    chars: usize,
    error: Option<String>,
}

#[derive(Serialize)]
struct ScrapeReport {
    ok: bool,
    engine: &'static str,
    elapsed_ms: u128,
    count: usize,
    results: Vec<ScrapeItem>,
}

#[derive(Serialize)]
struct DocItem {
    path: String,
    ext: String,
    ok: bool,
    text: String,
    chars: usize,
    size_bytes: u64,
}

#[derive(Serialize)]
struct ExtractReport {
    ok: bool,
    engine: &'static str,
    elapsed_ms: u128,
    count: usize,
    docs: Vec<DocItem>,
}

#[derive(Serialize)]
struct RagHit {
    path: String,
    score: usize,
    snippet: String,
}

#[derive(Serialize)]
struct RagReport {
    ok: bool,
    engine: &'static str,
    elapsed_ms: u128,
    query: String,
    hits: Vec<RagHit>,
}

#[derive(Serialize)]
struct CleanReport {
    ok: bool,
    engine: &'static str,
    elapsed_ms: u128,
    dir: String,
    removed_files: usize,
    freed_bytes: u64,
    freed_mb: f64,
}

fn clean_whitespace(s: &str) -> String {
    s.split_whitespace().collect::<Vec<_>>().join(" ")
}

fn extract_html_text(html_str: &str, max_chars: usize) -> (String, String) {
    let doc = Html::parse_document(html_str);
    let title = Selector::parse("title")
        .ok()
        .and_then(|sel| doc.select(&sel).next())
        .map(|el| clean_whitespace(&el.text().collect::<Vec<_>>().join(" ")))
        .unwrap_or_default();

    let mut chunks: Vec<String> = Vec::new();
    let sel_str = "h1, h2, h3, p, li, article, pre, code";
    if let Ok(sel) = Selector::parse(sel_str) {
        for el in doc.select(&sel) {
            let t = clean_whitespace(&el.text().collect::<Vec<_>>().join(" "));
            if t.len() >= 15 {
                chunks.push(t);
            }
        }
    }
    if chunks.is_empty() {
        if let Ok(body_sel) = Selector::parse("body") {
            if let Some(body) = doc.select(&body_sel).next() {
                chunks.push(clean_whitespace(&body.text().collect::<Vec<_>>().join(" ")));
            }
        }
    }
    let joined = chunks.join("\n");
    let truncated: String = joined.chars().take(max_chars).collect();
    (title, truncated)
}

fn scrape_one(url: &str, max_chars: usize) -> ScrapeItem {
    let agent = ureq::AgentBuilder::new()
        .timeout_connect(Duration::from_secs(8))
        .timeout_read(Duration::from_secs(12))
        .user_agent("Mozilla/5.0 (compatible; JP-AI-HARNESS-RustEngine/0.1)")
        .build();

    match agent.get(url).call() {
        Ok(resp) => match resp.into_string() {
            Ok(body) => {
                let (title, text) = extract_html_text(&body, max_chars);
                let chars = text.chars().count();
                ScrapeItem {
                    url: url.to_string(),
                    ok: true,
                    title,
                    text,
                    chars,
                    error: None,
                }
            }
            Err(e) => ScrapeItem {
                url: url.to_string(),
                ok: false,
                title: String::new(),
                text: String::new(),
                chars: 0,
                error: Some(format!("read_error: {}", e)),
            },
        },
        Err(e) => ScrapeItem {
            url: url.to_string(),
            ok: false,
            title: String::new(),
            text: String::new(),
            chars: 0,
            error: Some(format!("http_error: {}", e)),
        },
    }
}

fn cmd_scrape_batch(args: &[String]) {
    let t0 = Instant::now();
    let mut urls: Vec<String> = Vec::new();
    let mut max_chars: usize = 8000;

    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--urls-json" if i + 1 < args.len() => {
                if let Ok(parsed) = serde_json::from_str::<Vec<String>>(&args[i + 1]) {
                    urls.extend(parsed);
                }
                i += 2;
            }
            "--urls-file" if i + 1 < args.len() => {
                if let Ok(raw) = fs::read_to_string(&args[i + 1]) {
                    if let Ok(parsed) = serde_json::from_str::<Vec<String>>(&raw) {
                        urls.extend(parsed);
                    } else {
                        for line in raw.lines() {
                            let l = line.trim();
                            if l.starts_with("http") {
                                urls.push(l.to_string());
                            }
                        }
                    }
                }
                i += 2;
            }
            "--max-chars" if i + 1 < args.len() => {
                if let Ok(v) = args[i + 1].parse::<usize>() {
                    max_chars = v;
                }
                i += 2;
            }
            other if other.starts_with("http") => {
                urls.push(other.to_string());
                i += 1;
            }
            _ => i += 1,
        }
    }

    let results: Vec<ScrapeItem> = urls.par_iter().map(|u| scrape_one(u, max_chars)).collect();
    let report = ScrapeReport {
        ok: true,
        engine: "jp-rust-engine",
        elapsed_ms: t0.elapsed().as_millis(),
        count: results.len(),
        results,
    };
    println!("{}", serde_json::to_string(&report).unwrap_or_else(|_| "{}".into()));
}

fn is_text_ext(ext: &str) -> bool {
    matches!(
        ext,
        "txt" | "md" | "markdown" | "csv" | "json" | "html" | "htm" | "py" | "ts" | "tsx" | "js" | "rs" | "yaml" | "yml" | "toml"
    )
}

fn cmd_extract_docs(args: &[String]) {
    let t0 = Instant::now();
    let mut paths: Vec<PathBuf> = Vec::new();
    let mut max_chars: usize = 16000;

    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--dir" if i + 1 < args.len() => {
                for entry in WalkDir::new(&args[i + 1]).into_iter().flatten() {
                    if entry.file_type().is_file() {
                        paths.push(entry.into_path());
                    }
                }
                i += 2;
            }
            "--max-chars" if i + 1 < args.len() => {
                if let Ok(v) = args[i + 1].parse::<usize>() {
                    max_chars = v;
                }
                i += 2;
            }
            other => {
                paths.push(PathBuf::from(other));
                i += 1;
            }
        }
    }

    let docs: Vec<DocItem> = paths
        .par_iter()
        .map(|p| {
            let ext = p
                .extension()
                .and_then(|e| e.to_str())
                .unwrap_or("")
                .to_lowercase();
            let size_bytes = fs::metadata(p).map(|m| m.len()).unwrap_or(0);
            if !is_text_ext(&ext) {
                return DocItem {
                    path: p.to_string_lossy().to_string(),
                    ext,
                    ok: false,
                    text: String::new(),
                    chars: 0,
                    size_bytes,
                };
            }
            match fs::read_to_string(p) {
                Ok(raw) => {
                    let text: String = if ext == "html" || ext == "htm" {
                        extract_html_text(&raw, max_chars).1
                    } else {
                        raw.chars().take(max_chars).collect()
                    };
                    let chars = text.chars().count();
                    DocItem {
                        path: p.to_string_lossy().to_string(),
                        ext,
                        ok: true,
                        text,
                        chars,
                        size_bytes,
                    }
                }
                Err(_) => DocItem {
                    path: p.to_string_lossy().to_string(),
                    ext,
                    ok: false,
                    text: String::new(),
                    chars: 0,
                    size_bytes,
                },
            }
        })
        .collect();

    let report = ExtractReport {
        ok: true,
        engine: "jp-rust-engine",
        elapsed_ms: t0.elapsed().as_millis(),
        count: docs.len(),
        docs,
    };
    println!("{}", serde_json::to_string(&report).unwrap_or_else(|_| "{}".into()));
}

fn cmd_rag_search(args: &[String]) {
    let t0 = Instant::now();
    let mut root = String::from(".");
    let mut query = String::new();
    let mut limit: usize = 10;

    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--root" if i + 1 < args.len() => {
                root = args[i + 1].clone();
                i += 2;
            }
            "--query" if i + 1 < args.len() => {
                query = args[i + 1].clone();
                i += 2;
            }
            "--limit" if i + 1 < args.len() => {
                if let Ok(v) = args[i + 1].parse::<usize>() {
                    limit = v;
                }
                i += 2;
            }
            _ => i += 1,
        }
    }

    let terms: Vec<String> = query
        .to_lowercase()
        .split_whitespace()
        .filter(|w| w.len() >= 2)
        .map(|s| s.to_string())
        .collect();

    let files: Vec<PathBuf> = WalkDir::new(&root)
        .max_depth(5)
        .into_iter()
        .flatten()
        .filter(|e| {
            if !e.file_type().is_file() {
                return false;
            }
            let ext = e
                .path()
                .extension()
                .and_then(|x| x.to_str())
                .unwrap_or("")
                .to_lowercase();
            matches!(ext.as_str(), "md" | "txt" | "json")
        })
        .map(|e| e.into_path())
        .collect();

    let mut hits: Vec<RagHit> = files
        .par_iter()
        .filter_map(|p| {
            let raw = fs::read_to_string(p).ok()?;
            let low = raw.to_lowercase();
            let mut score = 0usize;
            for t in &terms {
                score += low.matches(t.as_str()).count();
            }
            if score == 0 {
                return None;
            }
            let snippet: String = raw.chars().take(360).collect();
            Some(RagHit {
                path: p.to_string_lossy().to_string(),
                score,
                snippet: clean_whitespace(&snippet),
            })
        })
        .collect();

    hits.sort_by(|a, b| b.score.cmp(&a.score));
    hits.truncate(limit);

    let report = RagReport {
        ok: true,
        engine: "jp-rust-engine",
        elapsed_ms: t0.elapsed().as_millis(),
        query,
        hits,
    };
    println!("{}", serde_json::to_string(&report).unwrap_or_else(|_| "{}".into()));
}

fn cmd_clean_temp(args: &[String]) {
    let t0 = Instant::now();
    let dir = args
        .iter()
        .position(|a| a == "--dir")
        .and_then(|idx| args.get(idx + 1))
        .cloned()
        .unwrap_or_default();

    let mut removed_files = 0usize;
    let mut freed_bytes = 0u64;
    if !dir.is_empty() && Path::new(&dir).exists() {
        for entry in WalkDir::new(&dir).into_iter().flatten() {
            if entry.file_type().is_file() {
                removed_files += 1;
                freed_bytes += entry.metadata().map(|m| m.len()).unwrap_or(0);
            }
        }
        let _ = fs::remove_dir_all(&dir);
    }

    let report = CleanReport {
        ok: true,
        engine: "jp-rust-engine",
        elapsed_ms: t0.elapsed().as_millis(),
        dir,
        removed_files,
        freed_bytes,
        freed_mb: (freed_bytes as f64) / (1024.0 * 1024.0),
    };
    println!("{}", serde_json::to_string(&report).unwrap_or_else(|_| "{}".into()));
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 {
        println!("{{\"ok\":true,\"engine\":\"jp-rust-engine\",\"version\":\"0.1.0\"}}");
        return;
    }
    match args[1].as_str() {
        "scrape-batch" => cmd_scrape_batch(&args[2..]),
        "extract-docs" => cmd_extract_docs(&args[2..]),
        "rag-search" => cmd_rag_search(&args[2..]),
        "clean-temp" => cmd_clean_temp(&args[2..]),
        _ => println!("{{\"ok\":false,\"error\":\"unknown command\"}}"),
    }
}
