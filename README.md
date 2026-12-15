# c0d3xpl0it.github.io

Source of https://c0d3xpl0it.github.io: a minimal, terminal-style site built with
Jekyll and terminal.css. GitHub Actions builds and publishes it on every commit
to `main` (about 1 to 2 minutes).

## Add a post

1. Write the post in Markdown.
2. Name the file `YYYY-MM-DD-short-title.md`, for example `2027-01-10-agent-red-teaming.md`.
   The date in the name is the publish date; the rest becomes the URL
   (`/posts/agent-red-teaming/`).
3. Put a front matter block at the very top. The smallest one that works is empty:

   ```yaml
   ---
   ---
   ```

   With an empty block, the first `# Heading` in the file becomes the title and an
   italic date line under it (like `*10 January 2027*`) is removed automatically.
   You can also set everything explicitly:

   ```yaml
   ---
   title: "Agent Red Teaming in Practice"
   description: "One or two sentences shown on the home page and in link previews."
   tags: [llm-security, agents, red-teaming]
   ---
   ```

4. Upload the file to the `_posts` folder (Add file > Upload files) and commit.

### Images

Upload images to `assets/img/posts/short-title/` (the same short title as the file
name) and link them by file name only: `![Diagram](diagram.png)`. Full paths such as
`/assets/img/posts/short-title/diagram.png` also work. To add a caption, put an italic
line directly under the image: `_Figure 1: what it shows._`

### Formulas, code and tables

- Formulas: use `$$ ... $$` blocks or ```` ```math ```` fences. They are detected
  automatically.
- Code: fenced code blocks with a language (```` ```python ````) get highlighting and a
  copy button.
- Tables: standard Markdown tables. They wrap text and scroll sideways on small screens.

### Banner image

Each post gets a unique abstract banner generated from its title. To use your own
image instead, add `image: /assets/img/posts/short-title/banner.png` to the front
matter. To get a different generated banner, add `banner_seed: any text`.

## Edit the profile

- Name, role, tagline, focus areas and links: `_config.yml`, under `author`.
- About text: `about.md`.
- Photo: upload `profile.jpg` (or `.png` / `.webp`) to `assets/img/`. It replaces the
  GitHub avatar everywhere automatically.

## Files

| Path | What it is |
| --- | --- |
| `_config.yml` | Site settings and profile |
| `_posts/` | Blog posts |
| `about.md` | About page text |
| `index.html`, `posts.html` | Home and post archive pages |
| `_layouts/`, `_includes/` | Page templates |
| `assets/css/site.css` | Theme colours and styles (dark and light) |
| `assets/js/site.js` | Generated banners, theme switch, contents list, copy buttons, tag filter |
| `_plugins/` | Build helpers for plain Markdown posts |
