"""
WhatsApp Image Sender using Selenium
Sends images from local paths to multiple contacts via WhatsApp Web
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import os


# ======================== CONFIGURATION ========================

# List of contact names (as they appear in WhatsApp)
CONTACTS = [
    "Iyinjesu Taiwo"
]

# Folder path containing images to send (all images in this folder will be sent)
IMAGE_FOLDER = "./images"

# Optional caption for images (set to None or "" for no caption)
CAPTION = "Check this out!"

# Wait time in seconds after sending to each contact
DELAY_BETWEEN_CONTACTS = 3

# ================================================================


def setup_driver():
    """Initialize Chrome driver"""
    options = webdriver.ChromeOptions()
    
    # Keep browser open and visible
    options.add_experimental_option("detach", True)
    
    driver = webdriver.Chrome(options=options)
    driver.maximize_window()
    return driver


def wait_for_whatsapp_login(driver, timeout=60):
    """Wait for user to scan QR code and WhatsApp to load"""
    print("🔄 Opening WhatsApp Web...")
    driver.get("https://web.whatsapp.com")
    
    print("⏳ Waiting for WhatsApp to load (scan QR if needed)...")
    try:
        # Wait for the search box to appear (indicates successful login)
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]'))
        )
        print("✅ WhatsApp loaded successfully!")
        time.sleep(2)  # Extra buffer
        return True
    except TimeoutException:
        print("❌ Timeout waiting for WhatsApp login")
        return False


def search_and_open_contact(driver, contact_name):
    """Search for a contact and open the chat"""
    try:
        # Click search box
        search_box = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]'))
        )
        search_box.click()
        time.sleep(0.5)
        
        # Clear previous search
        search_box.send_keys(Keys.CONTROL + "a")
        search_box.send_keys(Keys.BACKSPACE)
        time.sleep(0.3)
        
        # Type contact name
        search_box.send_keys(contact_name)
        time.sleep(1.5)
        
        # Click on the first result
        contact = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, f'//span[@title="{contact_name}"]'))
        )
        contact.click()
        time.sleep(1)
        print(f"  ✅ Opened chat with {contact_name}")
        return True
        
    except (TimeoutException, NoSuchElementException) as e:
        print(f"  ❌ Could not find contact: {contact_name}")
        return False


def send_images(driver, image_paths, caption=None):
    """Send images to the currently open chat"""
    try:
        # Click the attach button (try multiple selectors to handle DOM changes)
        attach_selectors = [
            ('xpath', '//div[@title="Attach"]'),
            ('xpath', '//button[@title="Attach"]'),
            ('xpath', '//div[@role="button"]//span[@data-icon="clip"]/ancestor::div[@role="button"]'),
            ('xpath', '//span[@data-icon="clip"]/..'),
            ('css', 'span[data-icon="clip"]'),
            # plus button seen in newer WhatsApp UI
            ('xpath', '//span[@data-icon="plus-rounded"]/ancestor::button'),
            ('xpath', '//span[@data-icon="plus-rounded"]'),
            ('css', 'span[data-icon="plus-rounded"]'),
            ('css', 'button[aria-haspopup="menu"]')
        ]

        attach_btn = None
        for kind, sel in attach_selectors:
            try:
                if kind == 'xpath':
                    el = driver.find_elements(By.XPATH, sel)
                else:
                    el = driver.find_elements(By.CSS_SELECTOR, sel)
                if el:
                    attach_btn = el[0]
                    print(f"  ℹ️  Found attach element using {kind} selector: {sel}")
                    break
            except Exception:
                continue

        if not attach_btn:
            print("  ❌ Attach button not found with known selectors")
            # Diagnostic: list data-icon values on page to help debugging
            try:
                icons = driver.execute_script(
                    'return Array.from(document.querySelectorAll("[data-icon]")).slice(0,40).map(e=>({icon:e.getAttribute("data-icon"), outer:e.outerHTML.slice(0,300)}));'
                )
                print("  ℹ️  Found data-icon elements (sample):")
                for item in icons[:40]:
                    print(f"    - {item.get('icon')} -> {item.get('outer')}")
            except Exception as ex:
                print(f"  ⚠️  Failed to dump data-icon elements: {ex}")
            return False

        try:
            attach_btn.click()
        except Exception:
            # try JS click as fallback
            driver.execute_script("arguments[0].click();", attach_btn)

        time.sleep(0.5)

        # Wait briefly for any file input to appear (common case)
        photo_video_input = None
        try:
            photo_video_input = WebDriverWait(driver, 3).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'input[type=file]'))
            )
            print("  ℹ️  Found file input via quick wait for input[type=file]")
        except Exception:
            # If no input, try clicking a menu item like 'Photos & Videos' then look again
            menu_text_options = [
                'Photos & Videos', 'Photo & Video', 'Photo', 'Photos', 'Document', 'Gallery'
            ]
            clicked_menu = False
            for txt in menu_text_options:
                try:
                    candidates = driver.find_elements(By.XPATH, f"//div[contains(.,'{txt}')] | //button[contains(.,'{txt}')]")
                    if candidates:
                        candidates[0].click()
                        print(f"  ℹ️  Clicked menu item containing text: {txt}")
                        clicked_menu = True
                        time.sleep(0.5)
                        break
                except Exception:
                    continue

            if clicked_menu:
                try:
                    photo_video_input = WebDriverWait(driver, 3).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, 'input[type=file]'))
                    )
                    print("  ℹ️  Found file input after opening menu")
                except Exception:
                    photo_video_input = None
        
        # Send all image paths to the file input
        absolute_paths = [os.path.abspath(path) for path in image_paths]
        # Join with newline works on many platforms for multiple files
        files_to_send = "\n".join(absolute_paths)
        photo_video_input.send_keys(files_to_send)
        time.sleep(2)
        
        # Add caption if provided
        if caption:
            caption_box = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]'))
            )

            # Try to avoid overlay intercepting clicks by disabling interfering buttons
            try:
                driver.execute_script(
                    "Array.from(document.querySelectorAll('button[title\u003d\"Add file\"],button[aria-label\u003d\"Add file\"],[title\u003d\"Add file\"]')).forEach(e=>e.style.pointerEvents='none');"
                )
            except Exception:
                pass

            try:
                WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]'))
                )
                caption_box.click()
                caption_box.send_keys(caption)
            except Exception:
                # Fallback: set caption via JS and dispatch input event
                try:
                    driver.execute_script(
                        "arguments[0].focus(); arguments[0].innerText = arguments[1]; arguments[0].dispatchEvent(new Event('input', {bubbles:true}));",
                        caption_box,
                        caption,
                    )
                except Exception as e:
                    print(f"  ⚠️ Failed to set caption via JS: {e}")
            time.sleep(0.5)

        # Click send button (wait until clickable), try multiple selectors and JS fallback
        send_selectors = [
            (By.XPATH, '//span[@data-icon="send"]'),
            (By.XPATH, '//button[@title="Send"]'),
            (By.XPATH, '//button[@aria-label="Send"]'),
            (By.CSS_SELECTOR, 'button[title*="Send"]'),
            (By.CSS_SELECTOR, 'button[aria-label*="Send"]'),
            (By.XPATH, '//div[@data-testid="send"]'),
        ]

        send_btn = None
        # Give more time for preview to render and send button to enable
        for kind, sel in send_selectors:
            try:
                send_btn = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((kind, sel))
                )
                print(f"  ℹ️  Found send element using selector: {sel}")
                break
            except Exception:
                send_btn = None
                continue

        if send_btn:
            try:
                send_btn.click()
            except Exception:
                try:
                    driver.execute_script("arguments[0].click();", send_btn)
                except Exception as e:
                    print(f"  ❌ Failed to click send button: {e}")
        else:
            # JS fallback: find any visible element that looks like a send button and click it
            try:
                js = '''
                function findAndClick(){
                    const candidates = Array.from(document.querySelectorAll('button,div,span'));
                    for(const el of candidates){
                        const icon = el.getAttribute && (el.getAttribute('data-icon') || el.getAttribute('aria-label') || el.getAttribute('title') || '');
                        if(icon && /send/i.test(icon)){
                            el.scrollIntoView({block:'center'});
                            el.click();
                            return true;
                        }
                        // also check inner text
                        if(el.innerText && /send/i.test(el.innerText)){
                            el.scrollIntoView({block:'center'});
                            el.click();
                            return true;
                        }
                    }
                    // try svg-based icons
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    for(const s of svgs){
                        if(s.outerHTML && /send/i.test(s.outerHTML)){
                            const p = s.closest('button') || s.closest('div') || s.closest('span');
                            if(p){ p.scrollIntoView({block:'center'}); p.click(); return true; }
                        }
                    }
                    return false;
                }
                return findAndClick();
                '''
                clicked = driver.execute_script(js)
                if not clicked:
                    print("  ❌ Could not find a clickable send element via JS fallback")
                else:
                    print("  ℹ️  Clicked send via JS fallback")
            except Exception as e:
                print(f"  ❌ JS fallback failed: {e}")
        time.sleep(2)
        
        print(f"  📤 Sent {len(image_paths)} image(s)")
        return True
        
    except Exception as e:
        import traceback
        print(f"  ❌ Error sending images: {repr(e)}")
        traceback.print_exc()
        # Save diagnostics: screenshot and full page source
        try:
            timestamp = int(time.time())
            screenshot = f"whatsapp_error_{timestamp}.png"
            pagefile = f"whatsapp_error_{timestamp}.html"
            driver.save_screenshot(screenshot)
            with open(pagefile, "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            print(f"  ℹ️  Saved screenshot to {screenshot} and page source to {pagefile}")
        except Exception as ex:
            print(f"  ⚠️  Failed to save diagnostics: {ex}")
        return False


def get_images_from_folder(folder_path):
    """Get all image files from the specified folder"""
    supported_formats = ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.heic')
    
    if not os.path.exists(folder_path):
        print(f"❌ Folder does not exist: {folder_path}")
        return []
    
    if not os.path.isdir(folder_path):
        print(f"❌ Path is not a directory: {folder_path}")
        return []
    
    image_files = []
    for filename in os.listdir(folder_path):
        if filename.lower().endswith(supported_formats):
            full_path = os.path.join(folder_path, filename)
            image_files.append(full_path)
    
    return sorted(image_files)


def main():
    """Main execution flow"""
    # Get all images from the folder
    image_paths = get_images_from_folder(IMAGE_FOLDER)
    
    if not image_paths:
        print("❌ No images found in the folder.")
        return
    
    print("🚀 Starting WhatsApp Image Sender...")
    print(f"📋 Contacts: {len(CONTACTS)}")
    print(f"🖼️  Images found: {len(image_paths)}")
    for img in image_paths:
        print(f"   - {os.path.basename(img)}")
    print()
    
    driver = setup_driver()
    
    try:
        # Wait for WhatsApp login
        if not wait_for_whatsapp_login(driver):
            return
        
        # Send images to each contact
        for i, contact in enumerate(CONTACTS, 1):
            print(f"[{i}/{len(CONTACTS)}] Processing: {contact}")
            
            if search_and_open_contact(driver, contact):
                if send_images(driver, image_paths, CAPTION):
                    print(f"  ✅ Successfully sent to {contact}")
                else:
                    print(f"  ⚠️  Failed to send to {contact}")
            
            # Delay between contacts
            if i < len(CONTACTS):
                print(f"  ⏳ Waiting {DELAY_BETWEEN_CONTACTS}s before next contact...")
                time.sleep(DELAY_BETWEEN_CONTACTS)
            print()
        
        print("🎉 All done! Browser will stay open.")
        
    except KeyboardInterrupt:
        print("\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
    finally:
        # Don't close driver - let user see results
        print("ℹ️  Close the browser window manually when done.")


if __name__ == "__main__":
    main()
