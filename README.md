# AI Assistant for Odoo 20 Community

The `20.0` branch contains the standalone `odoo_ai_chatbot` add-on. The original Odoo 19 code remains on `main`.

Open the wand in the top navigation to ask about contacts, records or totals. The assistant uses Odoo's ORM with the current user's permissions. It can read chatter and activities with `mail`, check availability with `stock`, and work with other installed business apps. It can also generate CSV files and PDFs for available reports.

Use the paperclip to attach PDFs, Word documents (.docx), Excel workbooks (.xlsx), CSV, UTF-8 text, Markdown, JPG, JPEG or PNG. Attach up to three files per message, with 8 MB per file and 12 MB combined. Ask a question with the upload or send the files to request a summary. With OCR installed, the server recognizes German and English on scanned PDF pages and document photos. Split PDFs that need OCR on more than 20 pages into excerpts.

## Install

1. Place `odoo_ai_chatbot` in a directory listed in the Odoo 20 Community add-ons path. Keep the technical folder name. The Odoo dependencies are `base` and `web`.
2. Update the Apps list in developer mode and install **AI Assistant**. The module uses `requests`, `pypdf`, `openpyxl` and `defusedxml`. Amazon Bedrock additionally needs `boto3` with Converse support.
3. Open **Settings → AI Assistant**. Choose a provider and enter a model identifier with tool-calling support. Save the settings.
4. Open the wand and ask “How many contacts do we have?” Check the result against the same user's Contacts view with equivalent filters.

| Provider | Configuration |
| --- | --- |
| Ollama | Server URL reachable from Odoo, e.g. `http://ollama:11434`. The client appends `/api/chat`. An API key is optional. |
| OpenAI | Model and API key. The client uses Chat Completions. |
| OpenAI-compatible | Base URL including its API prefix, usually `/v1`. The client appends `/chat/completions`. |
| Anthropic | Model and API key for the Messages API. |
| Amazon Bedrock | Model ID, AWS region and either AWS credentials or an instance role. |

For a containerized installation, localhost refers to the Odoo container. Use a reachable hostname for a separate model server. Recheck the key and URL whenever switching providers.

## Data and approvals

- Internal users can use the assistant and see their own conversations. The chosen provider receives conversation content and requested tool results. Review which service may receive your data before enabling it.
- The server extracts text from uploads. The provider receives extracted text from recent uploads, and their filenames and text are stored in the user's chat history. Original files are discarded after extraction. Deleting a conversation also removes its stored document text.
- Screen sharing starts off. If enabled it shares the page title and a recognized record reference. Specify list filters in your request. The assistant does not infer a search domain from visible labels.
- Business changes are disabled by default. Chat history, summaries and downloadable attachments are still stored. Enable **Allow changes after confirmation** only after testing permissions.
- Creating records, scheduling activities, updates, translations, deletions and permitted workflow buttons require a separate **Execute** click. The panel shows the proposal, IDs and a sample of current values. Proposals expire after ten minutes and are scoped to user, company and conversation. Typing “yes” cannot execute a proposal.
- Workflows requiring additional wizard input must be completed in the original Odoo form. A proposal captures record IDs. Field values may change before approval.

## Optional OCR for scans and document photos

Install the packages listed in `odoo_ai_chatbot/requirements-ocr.txt` for the Python version and platform running Odoo. Install the German (`deu.traineddata`) and English (`eng.traineddata`) models from [Tesseract tessdata_fast 4.1.0](https://github.com/tesseract-ocr/tessdata_fast/tree/4.1.0) and set `TESSDATA_PREFIX` to their directory.

For Docker deployments with a persistent read-only add-ons mount, place the optional packages in `.odoo_ai_chatbot_ocr/python` and the language models in `.odoo_ai_chatbot_ocr/tessdata`. Put `.odoo_ai_chatbot_ocr` alongside the `odoo_ai_chatbot` folder. This also works without setting `TESSDATA_PREFIX`. Keep the runtime owned and managed by the deployment operator.

OCR runs inside the existing document reader with a page limit and a processing timeout. Still images up to 50 megapixels are supported. Photo orientation is taken from the image metadata when available. The uploaded files and page images stay on the Odoo server. The configured AI provider receives the extracted text. Digital PDF pages use their existing text when it is readable.

## Tests

Use a disposable Community database with this repository on the Odoo add-ons path.

```sh
odoo -d assistant_test -i odoo_ai_chatbot --test-tags /odoo_ai_chatbot --stop-after-init
```

Tests use simulated provider responses. A live provider and any optional business apps need their own integration checks.

## Credits

LGPL-3. Based on AI Chatbot by Tarang Kushwaha and AI Assistant by NullNaveen.
