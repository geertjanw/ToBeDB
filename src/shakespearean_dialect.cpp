#include "shakespearean_dialect.hpp"

#include "shakespearean_text.hpp"
#include "shakespearean_words.hpp"
#include "duckdb/common/exception.hpp"
#include "duckdb/parser/peg/matcher_factory.hpp"
#include "duckdb/parser/peg/parsed_grammar.hpp"
#include "duckdb/parser/peg/tokenizer/tokenizer.hpp"
#include "duckdb/parser/peg/transformer/parse_result.hpp"

namespace duckdb {

//! Whether the token is a word that can be translated: a keyword or a name that is not quoted
static bool IsShakespeareanCandidate(const MatcherToken &token) {
	if (token.type != TokenType::KEYWORD && token.type != TokenType::IDENTIFIER) {
		return false;
	}
	return !token.unterminated && !token.text.empty() && token.text[0] != '"' && token.text[0] != '`';
}

//! Returns the keyword that a single Shakespearean word stands for, or nullptr
static optional_ptr<const string> TranslateShakespeareanWord(const string &word) {
	auto entry = ShakespeareanWords::Phrases().find(ShakespeareanText::NormalizeWord(word));
	if (entry == ShakespeareanWords::Phrases().end() || entry->second.size() != 1) {
		return nullptr;
	}
	return &entry->second[0];
}

//! Returns the translation of a name in one of the lists of built-in names, or nullptr
static optional_ptr<const string> TranslateShakespeareanName(const unordered_map<string, string> &names,
                                                             const string &name) {
	auto entry = names.find(ShakespeareanText::NormalizeWord(name));
	return entry == names.end() ? nullptr : &entry->second;
}

//===--------------------------------------------------------------------===//
// Tokenizer
//===--------------------------------------------------------------------===//
class ShakespeareanTokenizer : public Tokenizer {
public:
	explicit ShakespeareanTokenizer(const PEGKeywordHelper &keyword_helper) : Tokenizer(keyword_helper) {
	}

	bool TokenizeInput(TokenizerBehavior &behavior) const override {
		auto result = Tokenizer::TokenizeInput(behavior);
		Translate(behavior);
		return result;
	}

private:
	//! What a word of a translation is to DuckDB
	TokenType GetTokenType(const string &text) const {
		if (text == ";") {
			return TokenType::TERMINATOR;
		}
		if (StringUtil::CharacterIsDigit(text[0])) {
			return TokenType::NUMBER_LITERAL;
		}
		if (Tokenizer::CharacterIsOperator(text[0]) || Tokenizer::IsSingleByteOperator(text[0])) {
			return TokenType::OPERATOR;
		}
		return keyword_helper.IsKeyword(text) ? TokenType::KEYWORD : TokenType::IDENTIFIER;
	}

	//! Replaces the Shakespearean words and phrases by what they stand for. The tokens keep their position in the
	//! query.
	void Translate(TokenizerBehavior &behavior) const {
		auto &phrases = ShakespeareanWords::Phrases();
		auto &tokens = behavior.tokens;
		vector<string> words(tokens.size());
		bool found_word = false;
		for (idx_t i = 0; i < tokens.size(); i++) {
			if (IsShakespeareanCandidate(tokens[i])) {
				words[i] = ShakespeareanText::NormalizeWord(tokens[i].text);
				found_word = true;
			}
		}
		if (!found_word) {
			return;
		}
		// autocomplete only looks at the statement that is being typed
		const bool autocomplete = behavior.GetTerminator() == TokenType::END_OF_INPUT_AUTOCOMPLETE;
		const auto token_count = tokens.size();
		vector<MatcherToken> result;
		result.reserve(token_count);
		for (idx_t i = 0; i < token_count;) {
			// the longest phrase wins: FALLETH SHORT OF is <, although OF is a keyword by itself
			idx_t available = 0;
			while (available < ShakespeareanWords::MaxPhraseLength() && i + available < token_count &&
			       !words[i + available].empty()) {
				available++;
			}
			optional_ptr<const vector<string>> target;
			idx_t count = available;
			for (; count > 0; count--) {
				auto phrase = words[i];
				for (idx_t n = 1; n < count; n++) {
					phrase += " " + words[i + n];
				}
				auto entry = phrases.find(phrase);
				if (entry != phrases.end()) {
					target = &entry->second;
					break;
				}
			}
			if (!target) {
				result.push_back(std::move(tokens[i]));
				i++;
				continue;
			}
			const auto phrase_start = tokens[i].offset;
			const auto phrase_end = tokens[i + count - 1].offset + tokens[i + count - 1].length;
			if (target->empty()) {
				// a word that is only there for the sound of it (FORSOOTH) is a comment: the parser skips it, and the
				// shell gives it the colour of a comment
				behavior.PushToken(phrase_start, phrase_end, TokenType::COMMENT);
				if (tokens.size() > token_count) {
					result.push_back(std::move(tokens.back()));
					tokens.pop_back();
				}
			}
			for (idx_t n = 0; n < target->size(); n++) {
				// each word of the translation takes the place of a word of the phrase, as far as there are any
				auto &first = tokens[i + MinValue<idx_t>(n, count - 1)];
				auto &text = (*target)[n];
				auto type = GetTokenType(text);
				if (type == TokenType::TERMINATOR && autocomplete) {
					result.clear();
					continue;
				}
				MatcherToken token(text, first.offset, type);
				token.length = (n + 1 == target->size() ? phrase_end : first.offset + first.length) - first.offset;
				if (n == 0) {
					token.preceded_by_newline = tokens[i].preceded_by_newline;
					token.preceded_by_block_comment = tokens[i].preceded_by_block_comment;
				}
				result.push_back(std::move(token));
			}
			i += count;
		}
		tokens = std::move(result);
	}
};

//===--------------------------------------------------------------------===//
// Matchers
//===--------------------------------------------------------------------===//
//! If a token is a translated keyword, returns the word as the user typed it. Returns an empty string otherwise.
static string GetOriginalShakespeareanWord(const MatcherToken &token, optional_ptr<const string> source) {
	if (!source || token.offset + token.length > source->size()) {
		return string();
	}
	if (!(token.token_class & MatcherTokenClass::WORD)) {
		// an operator or a number can never be a name; the type of the token itself changes during matching
		return string();
	}
	auto word = source->substr(token.offset, token.length);
	if (word == token.text) {
		return string();
	}
	if (word.find_first_of(" \t\r\n") != string::npos) {
		// a phrase: its token covers several words
		return string();
	}
	auto keyword = TranslateShakespeareanWord(word);
	if (!keyword || !StringUtil::CIEquals(*keyword, token.text)) {
		// a word that stands for more than a keyword
		return string();
	}
	return word;
}

//! Matches an English keyword; when it is used as a name after all, the name is what the user typed
class ShakespeareanKeywordMatcher final : public KeywordMatcher {
public:
	ShakespeareanKeywordMatcher(const string &keyword, const KeywordInfo &info_p, const PEGKeywordHelper &helper)
	    : KeywordMatcher(keyword, info_p, helper), suggestion_info(info_p) {
		auto entry = ShakespeareanWords::Suggestions().find(keyword);
		if (entry != ShakespeareanWords::Suggestions().end()) {
			suggestion = entry->second;
		}
	}

	MatcherResult MatchAtomic(MatchState &state) const override {
		// matching moves the iterator, but the token stays where it is
		auto token = state.token_iterator.Current();
		auto result = KeywordMatcher::MatchAtomic(state);
		if (result.HasParseResult()) {
			auto original = GetOriginalShakespeareanWord(*token, state.token_iterator.Source());
			if (!original.empty()) {
				result.GetParseResult()->Cast<KeywordParseResult>().keyword = std::move(original);
			}
		}
		return result;
	}

	optional_idx GetDispatchLiteral(const GrammarLiteralTable &table) const override {
		if (literal_table.get() != &table || !literal_info.LiteralId()) {
			return optional_idx();
		}
		return optional_idx(literal_info.LiteralId());
	}

	SuggestionType AddSuggestionInternal(MatchState &state) const override {
		if (!suggestion.empty()) {
			AutoCompleteCandidate candidate(suggestion, SuggestionState::SUGGEST_KEYWORD, suggestion_info.score_bonus,
			                                CandidateType::KEYWORD);
			candidate.extra_char = suggestion_info.extra_char;
			state.AddSuggestion(MatcherSuggestion(std::move(candidate)));
		}
		return KeywordMatcher::AddSuggestionInternal(state);
	}

private:
	const KeywordInfo suggestion_info;
	string suggestion;
};

//! Wraps one of DuckDB's identifier matchers to restore names that were translated as keywords
class ShakespeareanNameMatcher final : public AtomicMatcher {
public:
	ShakespeareanNameMatcher(unique_ptr<Matcher> inner_p,
	                         optional_ptr<const unordered_map<string, string>> built_in_names_p)
	    : AtomicMatcher(inner_p->Type()), inner(std::move(inner_p)), built_in_names(built_in_names_p) {
	}

	MatcherResult MatchAtomic(MatchState &state) const override {
		auto token = state.token_iterator.Current();
		auto result = Inner().MatchAtomic(state);
		if (!result.HasParseResult() || result.GetParseResult()->type != ParseResultType::IDENTIFIER ||
		    token->text[0] == '"' || token->text[0] == '`') {
			return result;
		}
		auto original = GetOriginalShakespeareanWord(*token, state.token_iterator.Source());
		auto &identifier = result.GetParseResult()->Cast<IdentifierParseResult>().identifier;
		if (!original.empty()) {
			identifier = Identifier(std::move(original));
		}
		if (built_in_names) {
			// quoting a name skips this translation
			auto built_in_name = TranslateShakespeareanName(*built_in_names, identifier.GetIdentifierName());
			if (built_in_name) {
				identifier = Identifier(*built_in_name);
			}
		}
		return result;
	}

	SuggestionType AddSuggestionInternal(MatchState &state) const override {
		return inner->AddSuggestionInternal(state);
	}

	string ToString() const override {
		return inner->ToString();
	}

	void InitializeFirstSet(MatcherFirstSet &first_set, const GrammarLiteralTable &table) const override {
		Inner().InitializeFirstSet(first_set, table);
	}

private:
	const AtomicMatcher &Inner() const {
		return static_cast<const AtomicMatcher &>(*inner);
	}

private:
	unique_ptr<Matcher> inner;
	optional_ptr<const unordered_map<string, string>> built_in_names;
};

class ShakespeareanMatcherFactory : public MatcherFactory {
public:
	explicit ShakespeareanMatcherFactory(CreateMatcherFactoryInput &input)
	    : MatcherFactory(input.allocator, input.parsed_grammar, input.rules, input.keyword_helper,
	                     std::move(input.terminal_rules)),
	      helper(input.keyword_helper) {
	}

protected:
	unique_ptr<KeywordMatcher> CreateKeyword(const string &keyword, const KeywordInfo &info) const override {
		return make_uniq<ShakespeareanKeywordMatcher>(keyword, info, helper);
	}

private:
	const PEGKeywordHelper &helper;
};

//===--------------------------------------------------------------------===//
// Dialect
//===--------------------------------------------------------------------===//
void ShakespeareanDialect::ApplyGrammarChanges(GrammarChangesInput &input) {
	// TRANSMUTE(x INTO A NUMBER) reads better than TRANSMUTE(x HIGHT A NUMBER)
	auto rule = input.parsed_grammar.GetRule("CastArguments");
	if (!rule) {
		throw InternalException("The Shakespearean dialect requires a CastArguments rule");
	}
	auto transform_process = rule->transform_process;
	input.parsed_grammar.ReplaceRule("CastArguments <- Expression ('AS' / 'INTO' / 'TO') Type",
	                                 std::move(transform_process));
}

unique_ptr<Tokenizer> ShakespeareanDialect::CreateTokenizer(CreateTokenizerInput &input) {
	return make_uniq<ShakespeareanTokenizer>(input.keyword_helper);
}

unique_ptr<MatcherFactory> ShakespeareanDialect::CreateMatcherFactory(CreateMatcherFactoryInput &input) {
	for (auto &entry : input.terminal_rules) {
		auto &rule_name = entry.first;
		if (entry.second->Type() != MatcherType::VARIABLE || rule_name == "SettingName") {
			// settings only have modern names; this also makes SHOW work: REVEAL TABLES is SHOW TABLES
			continue;
		}
		optional_ptr<const unordered_map<string, string>> built_in_names;
		if (rule_name == "FunctionName" || rule_name == "TableFunctionName") {
			built_in_names = &ShakespeareanWords::Functions();
		} else if (rule_name == "TypeName") {
			built_in_names = &ShakespeareanWords::Types();
		}
		entry.second = make_uniq<ShakespeareanNameMatcher>(std::move(entry.second), built_in_names);
	}
	return make_uniq<ShakespeareanMatcherFactory>(input);
}

} // namespace duckdb
