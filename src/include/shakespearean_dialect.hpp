#pragma once

#include "duckdb/parser/peg/dialect_extension.hpp"

namespace duckdb {

//! DuckDB's own SQL dialect, with the words of Shakespeare's English accepted next to the modern ones.
//!
//! The tokenizer replaces every Shakespearean word or phrase by what it stands for, so DuckDB's grammar can be used as
//! is. A word that turns out to be used as a name (a column called kind, say) gets its original spelling back in the
//! matchers.
class ShakespeareanDialect : public DialectExtension {
public:
	static constexpr const char *NAME = "shakespearean";

public:
	ShakespeareanDialect() : DialectExtension(NAME) {
	}

	void ApplyGrammarChanges(GrammarChangesInput &input) override;
	unique_ptr<Tokenizer> CreateTokenizer(CreateTokenizerInput &input) override;
	unique_ptr<MatcherFactory> CreateMatcherFactory(CreateMatcherFactoryInput &input) override;
};

} // namespace duckdb
