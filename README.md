# WhatsApp Image Sender (Selenium)

Minimal script that uses Selenium to open WhatsApp Web (visible Chrome) and send all images
from a configured local folder to one or more contacts.

## Quick start

1. Create and activate a Python virtualenv (recommended):

	 ```bash
	 python -m venv .venv
	 source .venv/bin/activate   # macOS / Linux
	 # .venv\Scripts\activate   # Windows (PowerShell: .\.venv\Scripts\Activate.ps1)
	 ```

2. Install dependencies:

	 ```bash
	 pip install -r requirements.txt
	 ```

3. Edit configuration in `whatsapp_image_sender.py`:

	 - `CONTACTS` — list of contact names exactly as they appear in WhatsApp (strings).
	 - `IMAGE_FOLDER` — path to the folder containing images to send (use a relative or absolute path).
	 - `CAPTION` — optional caption text for the images; set to `""` for no caption.
	 - `DELAY_BETWEEN_CONTACTS` — seconds to wait between contacts.

	 Example (inside `whatsapp_image_sender.py`):
	 ```python
	 CONTACTS = ["Alice", "Bob"]
	 IMAGE_FOLDER = "images"        # relative folder inside project
	 CAPTION = "Here are the photos"
	 DELAY_BETWEEN_CONTACTS = 3
	 ```

4. Run the script (Chrome will open visibly):

	 ```bash
	 python whatsapp_image_sender.py
	 ```

	 - On first run you will need to scan the WhatsApp Web QR code.
	 - The script prints found images and progress as it runs.

## Supported image formats

- `.jpg`, `.jpeg`, `.png`, `.gif`, `.bmp`, `.webp`, `.heic`