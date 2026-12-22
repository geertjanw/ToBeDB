#pragma once

#include "duckdb/common/string.hpp"
#include "duckdb/common/unordered_map.hpp"
#include "duckdb/common/vector.hpp"

namespace duckdb {

//! Shakespearean to DuckDB, keyed by ShakespeareanText::NormalizeWord. Generated from translations/*.tsv.
struct ShakespeareanWords {
	//! One or more words, separated by a space, and what they stand for in DuckDB: keywords, names, operators and
	//! numbers. ";" ends the statement, and an empty list is for words that are only there for the sound of them.
	static const unordered_map<string, vector<string>> &Phrases();
	//! The number of words in the longest phrase
	static idx_t MaxPhraseLength();
	static const unordered_map<string, string> &Functions();
	static const unordered_map<string, string> &Types();
	//! The other way around: the spelling that autocomplete offers for an English keyword
	static const unordered_map<string, string> &Suggestions();
};

} // namespace duckdb
