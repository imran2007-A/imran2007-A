# Add a project

## The easy way: tag the repo

1. Open the repo on GitHub and press the gear next to **About**.
2. Write a short description. This is what the screen shows.
3. Under **Topics**, add `showcase` and save.

The device picks it up once a day. To see it now, open the **Actions** tab here, choose **Redraw device** and press **Run workflow**.

To take a project off, remove the tag.

## The custom way: your own icon, colour and demo

Copy a block in `projects.json` and change the words.

- `screen` is the text on the display. `|` starts a new line. Keep lines under 20 letters.
- `demo` is `file`, `council`, `island` or `signal`. Leave `""` for a large first letter.
- Order matters. The first 8 get a key and a demo, and everything after that goes into the library screen.
