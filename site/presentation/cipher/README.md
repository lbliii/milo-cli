# Cipher for Milo

Follow the punched tape to the console. Turn the dial, select an output key or press Feed to print the current example again.

## How it fits into Furatena

This is a repository-local [Furatena presentation pack](https://github.com/lbliii/furatena/blob/main/docs/PRESENTATION_PACKS.md). It overrides selected views in the docs layout. Lagoon still provides search, appearance controls and the documentation reader. The same Markdown supplies HTML, search, catalog and agent exports.

```yaml
presentation:
  layout: docs
  skin: lagoon
  overrides: [cipher]
  trusted_capabilities: [scripts]
```

The manifest declares the homepage and the assets. The separate top-level `overrides` mapping in `site/docs.yaml` routes the product and use-case pages to `templates/views/showcase.html`. Keep those routes with the pack. To return to the stock views, remove both mappings together.

## Make it your own

The poster and split wordmark live in `templates/partials/`. The console replays examples from the greet command on the typed commands page. It never executes Python, starts an MCP server or sends input anywhere. The initial CLI printout is static. Review `scripts/console.js` before granting script trust. Only the homepage loads it.

Start with the heading and examples in `templates/views/home.html`. Edit the primary links in `templates/layouts/showcase.html`, the site icon in `site/theme/assets/branding/` and the guide copy under `site/content/`. Keep the root class on the layout so the pack's selectors stay off the reader. When adapting the pack to another project, update its site-specific links and route mappings too.

## Preview locally

From the repository root with the publisher in `site/publisher.txt` installed (Furatena 0.3.0), run

```sh
fura --app-root site theme inspect views/home.html --json
fura --app-root site check --content-only --warnings-as-errors
fura --app-root site serve
```

Check that the active template path includes `presentation/cipher/`. Test the controls by keyboard, switch to dark mode and open an article from search. The Pages build also verifies the exported assets, section links, search entries and Markdown files under the repository prefix.
