// Prints what the parser.c of a grammar holds, as lines of numbers. grammars.py builds it once for
// each grammar. Its lexers are code, which is asked here for what it does in each state with each letter.
#include <stdlib.h>
#include "tree_sitter/parser.h"
#undef START_LEXER
#undef ADVANCE
#undef ADVANCE_MAP
#undef SKIP
#undef ACCEPT_TOKEN
#undef END_STATE
static int went, skipped, took;
#define START_LEXER() bool result = false; bool skip = false; UNUSED bool eof = false; int32_t lookahead = lexer->lookahead; (void)skip; (void)result;
#define ADVANCE(s) { went = s; skipped = 0; return true; }
#define ADVANCE_MAP(...) { static const uint16_t map[] = { __VA_ARGS__ }; for (uint32_t i = 0; i < sizeof(map) / sizeof(map[0]); i += 2) if (map[i] == lookahead) { went = map[i + 1]; skipped = 0; return true; } }
#define SKIP(s) { went = s; skipped = 1; return true; }
#define ACCEPT_TOKEN(s) { took = s; }
#define END_STATE() return result;
#include PARSER
#define N(a) (int)(sizeof(a) / sizeof((a)[0]))
#include <stdio.h>
static bool at_end;
static bool is_end(const TSLexer *l) { (void)l; return at_end; }
static int step(bool (*lex)(TSLexer *, TSStateId), int state, int32_t c, bool end) {
  TSLexer l = {.lookahead = c, .eof = is_end};
  at_end = end; went = -1; skipped = 0; took = -1;
  lex(&l, state);
  return went < 0 ? -1 : went * 2 + skipped;
}
static void lexer(const char *name, bool (*lex)(TSLexer *, TSStateId), int states) {
  for (int s = 0; s < states; s++) {
    int end = step(lex, s, 0, true);
    printf("%s %d %d %d", name, s, took, end);
    int last = -1; 
    for (int32_t c = 0; c <= 0x10FFFF; c++) {
      int to = step(lex, s, c, false);
      if (to != last) { printf(" %d:%d", c, to); last = to; }
    }
    printf("\n");
  }
}
extern const TSLanguage *LANG(void);
int main(int argc, char **argv) {
  const TSLanguage *l = LANG();
  int lexes = atoi(argv[1]), words = atoi(argv[2]);
  printf("counts %u %u %u %u %u %u %u %u %u %u\n", l->symbol_count, l->alias_count, l->token_count, l->external_token_count, l->state_count, l->large_state_count, l->production_id_count, l->field_count, l->max_alias_sequence_length, l->keyword_capture_token);
  for (uint32_t i = 0; i < l->symbol_count + l->alias_count; i++) printf("symbol %d %d %s\n", l->symbol_metadata[i].visible, l->symbol_metadata[i].named, l->symbol_names[i]);
  for (uint32_t i = 1; i <= l->field_count; i++) printf("field %s\n", l->field_names[i]);
  for (uint32_t s = 0; s < l->state_count; s++) {
    printf("row %u", s);
    if (s < l->large_state_count) { for (uint32_t i = 0; i < l->symbol_count; i++) if (l->parse_table[s * l->symbol_count + i]) printf(" %u:%u", i, l->parse_table[s * l->symbol_count + i]); }
    else { const uint16_t *d = &l->small_parse_table[l->small_parse_table_map[s - l->large_state_count]]; int groups = *d++; while (groups--) { int v = *d++, n = *d++; while (n--) printf(" %u:%u", *d++, v); } }
    printf("\n");
    printf("mode %u %u %u\n", l->lex_modes[s].lex_state, l->lex_modes[s].external_lex_state, MODE_SET(l->lex_modes[s]));
  }
  for (int i = 0; i < N(ts_parse_actions);) {
    const TSParseActionEntry *e = &l->parse_actions[i];
    printf("actions %d %d", i, e->entry.reusable);
    for (int k = 1; k <= e->entry.count; k++) { TSParseAction a = e[k].action;
      if (a.type == TSParseActionTypeShift) printf(" s:%d:%d:%d", a.shift.state, a.shift.extra, a.shift.repetition);
      else if (a.type == TSParseActionTypeReduce) printf(" r:%d:%d:%d:%d", a.reduce.symbol, a.reduce.child_count, a.reduce.dynamic_precedence, a.reduce.production_id);
      else printf(a.type == TSParseActionTypeAccept ? " a" : " e"); }
    printf("\n"); i += 1 + e->entry.count;
  }
  for (uint32_t p = 0; p < l->production_id_count; p++) {
    printf("fields");
    for (int i = 0; i < l->field_map_slices[p].length; i++) { TSFieldMapEntry e = l->field_map_entries[l->field_map_slices[p].index + i]; printf(" %d:%d:%d", e.field_id, e.child_index, e.inherited); }
    printf("\nalias");
    for (int i = 0; i < l->max_alias_sequence_length; i++) printf(" %d", p ? l->alias_sequences[p * l->max_alias_sequence_length + i] : 0);
    printf("\n");
  }
  #ifdef EXTERNAL
  for (int e = 0; e < N(ts_external_scanner_states); e++) { printf("ext"); for (uint32_t i = 0; i < l->external_token_count; i++) printf(" %d", l->external_scanner.states[e * l->external_token_count + i]); printf("\n"); }
  printf("extsym"); for (uint32_t i = 0; i < l->external_token_count; i++) printf(" %d", l->external_scanner.symbol_map[i]); printf("\n");
#endif
#ifdef RESERVED
  for (int i = 0; i < N(ts_reserved_words); i++) { printf("reserved"); for (int k = 0; k < N(ts_reserved_words[0]); k++) printf(" %d", ts_reserved_words[i][k]); printf("\n"); }
#endif
  lexer("lex", l->lex_fn, lexes);
  if (l->keyword_lex_fn) lexer("word", l->keyword_lex_fn, words);
}
