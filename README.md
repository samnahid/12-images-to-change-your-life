# 12 images to change your life

An animated slide deck drawn entirely in code. Every picture is hand-written SVG and every movement is CSS or SVG animation: no image files, no video, no JavaScript framework. Each click brings in the next part of the drawing, so a speaker can tell the story step by step. Each slide has the original English text and one line of Bangla.

![The cover slide](docs/cover.png)

Slides by [shamim.website](https://shamim.website). The ideas and original drawings belong to their artists: see [CREDITS.md](CREDITS.md).

## See it

Download the repository and open `index.html` in a browser. Nothing to install.

| Key | What it does |
| --- | --- |
| → ↓ Space Page Down, or click | Next part, then the next slide |
| ← ↑ Page Up, or click the left side | Back one part |
| Home / End | First / last slide |
| R | Start this slide again |
| N | Bangla speaker notes |
| F | Full screen |

Add `#5` to the address to open slide 5. If your system asks for reduced motion, the slides stay still. The fonts come from Google Fonts, so without internet the deck works but the lettering looks different.

## Change it

You need Python 3.9 or later, with no extra packages.

```
python3 build.py
```

| File | What it is |
| --- | --- |
| `build.py` | Draws every slide. Edit text, colours and timing here. `STEPS` sets what each click brings. |
| `notes.json` | Bangla speaker notes |
| `player.html` | The page around the slides: keys, buttons, full screen |
| `deck/` | Built: one HTML file per slide, plus the shared `deck.css` |
| `index.html` | Built: the whole deck in one file |

Do not edit `deck/` or `index.html` by hand, because the next build overwrites them.

## বাংলায়

১২টা ছবি, কোড দিয়ে আঁকা ও অ্যানিমেট করা। রিপোজিটরি ডাউনলোড করে `index.html` ব্রাউজারে খুললেই চলবে। প্রতি ক্লিকে (বা → / Space চাপলে) ছবির পরের অংশ আসে। আগের ধাপে যেতে ←, বাংলা নোট দেখতে N, ফুল স্ক্রিন করতে F চাপুন। কোড সবাই ব্যবহার করতে পারবেন, তবে মূল ছবির আইডিয়া ও ডিজাইন শিল্পীদের নিজেদের।

## License

The code is under the [MIT License](LICENSE). That covers `build.py`, `player.html`, the CSS and the animation.

It does not cover the designs the slides are based on: the compositions, characters and English wording belong to the artists in [CREDITS.md](CREDITS.md). Ask them before you use those designs, especially for anything commercial.
