# Put a picture on your keychain — no code

Six cards, also as images: [`card-1.png`](card-1.png) … [`card-6.png`](card-6.png).
Open [`guide.html`](guide.html) in a browser to re-render them.

## The 30-second version

1. **Plug in** — Mac → adapter → USB-A→USB-C cable → board (USB-A end on the Mac; never C-to-C).
2. **Open** `Desktop → 💡Startupss → Hackathon → Picky` and **double-click `Picky Picture.command`**.
3. **Pick a photo**, click Choose, pick a background (**Flat pink / Flat dark / Keep photo**).
4. **Wait ~1 minute.** It converts, builds, and sends over USB. When it says *Done!*, look at the screen.

## How the pieces connect

```
photo  →  Picky Picture.command  →  tools/photo2pix.py  →  out/keychain.pix  →  firmware/cyd_hello/demo_pix.h
       →  arduino-cli compile (esp32:esp32:esp32)  →  upload over /dev/cu.usbserial-1110  →  screen
```

- `tools/photo2pix.py` turns the photo into a 160×120, 16-colour image, removes the background and writes a `.pix` blob.
- `Picky Picture.command` embeds that blob into `firmware/cyd_hello/demo_pix.h`, compiles the sketch, and uploads it at 115200 baud.
- The board runs `firmware/cyd_hello/cyd_hello.ino`, which decodes the blob with `firmware/pixfmt.h` and scales it 2× to fill the 320×240 screen.

## If something goes wrong

| What you see | What to do |
|---|---|
| "I cannot see the board" | Unplug USB-A, plug it back in, wait 3 s, double-click again |
| Upload fails / "did not answer" | Same — replug, retry; close any Serial Monitor holding the port |
| Picture cut awkwardly | The crop is automatic (4:3, biased to the top). Run the tool with `--crop x0,y0,x1,y1` or `--crop-y 0..1` |
| Odd colours on screen | Panel colour order / inversion — tell Case (ST7789 BGR + INVON flags) |
| Background colour wrong | Re-run and pick another background button, or `--bg "#rrggbb"` |
