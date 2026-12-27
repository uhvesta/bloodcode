// Brings the window before all others on X11, as gpui does it: `ui` has no way to. On Wayland no
// program may do that by itself, and there it does nothing.
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#if defined(__has_include)
#if __has_include(<xcb/xcb.h>)
#define HAS_XCB 1
#include <xcb/xcb.h>
#endif
#endif

#ifdef HAS_XCB
// As `ui` names its libraries: only where they are there.
__asm__(".section .deplibs,\"MS\",%0x6fff4c04,1\n.asciz \"xcb\"\n.previous");

static xcb_atom_t atom(xcb_connection_t *c, const char *name) {
    xcb_intern_atom_reply_t *r = xcb_intern_atom_reply(c, xcb_intern_atom(c, 1, (uint16_t)strlen(name), name), NULL);
    xcb_atom_t a = r ? r->atom : XCB_ATOM_NONE;
    free(r);
    return a;
}

static uint32_t number_in(xcb_connection_t *c, xcb_window_t w, xcb_atom_t key) {
    xcb_get_property_reply_t *r = xcb_get_property_reply(c, xcb_get_property(c, 0, w, key, XCB_ATOM_CARDINAL, 0, 1), NULL);
    uint32_t n = 0;
    if (r && r->format == 32 && xcb_get_property_value_length(r) >= 4) memcpy(&n, xcb_get_property_value(r), 4);
    free(r);
    return n;
}

// The window of this process below `at`, however deep a window manager has put it.
static xcb_window_t own(xcb_connection_t *c, xcb_window_t at, xcb_atom_t pid, int deep) {
    if (number_in(c, at, pid) == (uint32_t)getpid()) return at;
    if (deep == 0) return XCB_NONE;
    xcb_query_tree_reply_t *r = xcb_query_tree_reply(c, xcb_query_tree(c, at), NULL);
    if (!r) return XCB_NONE;
    xcb_window_t found = XCB_NONE;
    const xcb_window_t *all = xcb_query_tree_children(r);
    for (int i = 0; i < xcb_query_tree_children_length(r) && !found; i++) found = own(c, all[i], pid, deep - 1);
    free(r);
    return found;
}
#endif

void ch_x11_front(void) {
#ifdef HAS_XCB
    if (!getenv("DISPLAY")) return;
    xcb_connection_t *c = xcb_connect(NULL, NULL);
    if (!xcb_connection_has_error(c)) {
        xcb_window_t root = xcb_setup_roots_iterator(xcb_get_setup(c)).data->root;
        xcb_atom_t pid = atom(c, "_NET_WM_PID"), active = atom(c, "_NET_ACTIVE_WINDOW");
        xcb_window_t w = pid ? own(c, root, pid, 4) : XCB_NONE;
        if (w) {
            xcb_client_message_event_t e = { .response_type = XCB_CLIENT_MESSAGE, .format = 32, .window = w, .type = active, .data.data32 = { 1, XCB_CURRENT_TIME } };
            if (active) xcb_send_event(c, 0, root, XCB_EVENT_MASK_SUBSTRUCTURE_REDIRECT | XCB_EVENT_MASK_SUBSTRUCTURE_NOTIFY, (const char *)&e);
            xcb_set_input_focus(c, XCB_INPUT_FOCUS_POINTER_ROOT, w, XCB_CURRENT_TIME);
            xcb_flush(c);
            // It is sent once the server has answered something that comes after it.
            free(xcb_get_input_focus_reply(c, xcb_get_input_focus(c), NULL));
        }
    }
    xcb_disconnect(c);
#endif
}
