### Nextora Theme 16

theme app for version 16

### Installation

You can install this app using the [bench](https://github.com/frappe/bench) CLI:

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch version-16
bench install-app nextora_theme_16
```

### Theme Settings

After installing, open **Nextora Theme Settings** (search it in the awesome bar). By default the desk uses the Studio layout (Brand Glow background, glass panels,
pill buttons, app rail with labels, menu search); every other option left on its default changes nothing.

| Tab | What it controls |
| --- | --- |
| Branding | Brand name, app logo (+ dark-mode logo), login logo, favicon, loading screen, sidebar header icon |
| Colors & Layout | Brand color (presets or custom), sidebar style, main section, forms & tables, corner radius, density |
| Layout | Classic or Studio layout, background, glass panels, button shape, app rail, sidebar menu search |
| Typography | Font family (Google Fonts or locally installed), text size |
| Login Page | Layout (Default / Card / Split Screen), background (color / gradient / image), logo height |
| Advanced | Custom CSS for the desk and website pages |

Changes preview live on the settings form. Other users get them on their next page reload.

#### How it works

- `nextora_theme_16/theme.py` compiles the settings into CSS. It only overrides Frappe's own design
  tokens (`--primary`, `--btn-primary`, `--surface-menu-bar`, `--border-radius`, `--font-stack`...),
  so everything Frappe builds on those tokens follows the theme, including future v16 updates.
- The desk receives the compiled theme through boot (`extend_bootinfo`) and
  `public/js/nextora_theme.bundle.js` adds it to the page before the desk renders.
- Website pages and the login page receive it through `update_website_context` (`head_html`),
  which also sets the favicon, loading screen image, page title and login logo.
- To add a new option: add the field to the DocType, read it in `build_css()` (or
  `build_login_css()`), and add its fieldname to `PREVIEW_FIELDS` in the form script.

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/nextora_theme_16
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade
### CI

This app can use GitHub Actions for CI. The following workflows are configured:

- CI: Installs this app and runs unit tests on every push to `develop` branch.
- Linters: Runs [Frappe Semgrep Rules](https://github.com/frappe/semgrep-rules) and [pip-audit](https://pypi.org/project/pip-audit/) on every pull request.


### License

mit
