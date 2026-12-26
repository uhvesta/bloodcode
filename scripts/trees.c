// What the C library of tree-sitter makes of files, for trees.py. Without arguments it says which kinds
// of nodes and which fields the grammar LANG has. With a list of files and what each kind and field is
// called here, it prints every node: its kind, its field, where it begins and ends and the next one after
// all that is in it. The time that parsing took comes last.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <tree_sitter/api.h>

extern const TSLanguage *LANG(void);

typedef struct { int kind, field; unsigned from, to, next; } Row;
static Row *rows;
static unsigned count, room;
static int kinds[1 << 16], fields[1 << 10];

static void walk(TSTreeCursor *c) {
  do {
    TSNode x = ts_tree_cursor_current_node(c);
    if (count == room) rows = realloc(rows, (room = room ? room * 2 : 1 << 16) * sizeof(Row));
    unsigned me = count++;
    TSSymbol s = ts_node_symbol(x);
    rows[me] = (Row){s == 65535 ? 1 : kinds[s], fields[ts_tree_cursor_current_field_id(c)], ts_node_start_byte(x), ts_node_end_byte(x), 0};
    if (ts_tree_cursor_goto_first_child(c)) { walk(c); ts_tree_cursor_goto_parent(c); }
    rows[me].next = count;
  } while (ts_tree_cursor_goto_next_sibling(c));
}

int main(int argc, char **argv) {
  const TSLanguage *l = LANG();
  unsigned symbols = ts_language_symbol_count(l), all = ts_language_field_count(l);
  if (argc < 3) {
    for (unsigned s = 0; s < symbols; s++) {
      TSSymbolType t = ts_language_symbol_type(l, s);
      printf("kind %u %d %d %s\n", s, t == TSSymbolTypeRegular || t == TSSymbolTypeAnonymous, t == TSSymbolTypeRegular, ts_language_symbol_name(l, s));
    }
    for (unsigned f = 1; f <= all; f++) printf("field %u %s\n", f, ts_language_field_name_for_id(l, f));
    return 0;
  }
  char line[4096];
  unsigned id, to;
  FILE *f = fopen(argv[1], "r");
  while (fgets(line, sizeof line, f))
    if (sscanf(line, "kind %u %u", &id, &to) == 2) kinds[id] = to;
    else if (sscanf(line, "field %u %u", &id, &to) == 2) fields[id] = to;
  fclose(f);
  TSParser *p = ts_parser_new();
  ts_parser_set_language(p, l);
  double spent = 0;
  f = fopen(argv[2], "r");
  while (fgets(line, sizeof line, f)) {
    line[strcspn(line, "\n")] = 0;
    FILE *g = fopen(line, "rb");
    fseek(g, 0, SEEK_END);
    long n = ftell(g);
    rewind(g);
    char *text = malloc(n + 1);
    if (fread(text, 1, n, g) != (size_t)n) return 1;
    fclose(g);
    struct timespec a, b;
    clock_gettime(CLOCK_MONOTONIC, &a);
    TSTree *tree = ts_parser_parse_string(p, NULL, text, n);
    clock_gettime(CLOCK_MONOTONIC, &b);
    spent += (b.tv_sec - a.tv_sec) * 1e3 + (b.tv_nsec - a.tv_nsec) / 1e6;
    TSNode root = ts_tree_root_node(tree);
    TSTreeCursor c = ts_tree_cursor_new(root);
    count = 0;
    walk(&c);
    ts_tree_cursor_delete(&c);
    printf("%s%s\n", line, ts_node_has_error(root) ? " bad" : "");
    for (unsigned i = 0; i < count; i++) printf("%d %d %u %u %u\n", rows[i].kind, rows[i].field, rows[i].from, rows[i].to, rows[i].next);
    ts_tree_delete(tree);
    free(text);
  }
  fprintf(stderr, "%.0f\n", spent);
}
