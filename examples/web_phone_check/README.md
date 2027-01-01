# Phone field fixture

A real GUI field sits at the bottom of the view. `sack build
examples/web_phone_check --web` copies its ordinary desktop main into the browser.
A phone-flow case with `"phone": true, "field": true` taps it, types `Ada`,
contracts the viewport and requires the actual text-input anchor to stay visible.
No physical phone keyboard or new component is involved.
