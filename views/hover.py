"""Event helpers for composite widgets (a card is many tk widgets, not one)."""
import tkinter


def walk(widget, skip: tuple = ()):
    """Yield widget and all its descendants, pruning subtrees of the `skip` types."""
    if isinstance(widget, skip):
        return
    yield widget
    children = list(widget.winfo_children())
    # customtkinter leaves a widget's own background canvas out of its children, but
    # that canvas is what the pointer is over wherever there is no text
    canvas = getattr(widget, "_canvas", None)
    if canvas is not None and canvas not in children:
        children.append(canvas)
    for child in children:
        yield from walk(child, skip)


def bind_tree(widget, sequence: str, func, skip: tuple = ()) -> None:
    for w in walk(widget, skip):
        # plain tkinter bind with "+" keeps customtkinter's own bindings intact
        tkinter.Misc.bind(w, sequence, func, "+")


def _pointer_inside(widget) -> bool:
    try:
        under = widget.winfo_containing(*widget.winfo_pointerxy())
    except (KeyError, tkinter.TclError):
        return False
    path = str(widget)
    return under is not None and (str(under) == path or str(under).startswith(path + "."))


def bind_hover(widget, on_enter, on_leave) -> None:
    """Call on_enter/on_leave only when the pointer crosses the widget's outer edge."""
    state = {"inside": False}

    def enter(_event=None):
        if not state["inside"]:
            state["inside"] = True
            on_enter()

    def leave(_event=None):
        if state["inside"] and widget.winfo_exists() and not _pointer_inside(widget):
            state["inside"] = False
            on_leave()

    bind_tree(widget, "<Enter>", enter)
    bind_tree(widget, "<Leave>", leave)
