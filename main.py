import re
import asyncio
from playwright.async_api import async_playwright
import time


async def handle_cookie_consent(page):
    """
    Handle various cookie consent banners that might appear
    """
    # Common cookie consent selectors to try
    cookie_selectors = [
        # Generic cookie consent buttons
        'button[id*="cookie"][id*="accept"]',
        'button[class*="cookie"][class*="accept"]',
        'button[id*="accept"][id*="cookie"]',
        'button[class*="accept"][class*="cookie"]',
        '.cookie-accept',
        '.accept-cookies',
        '#accept-cookies',
        '#cookie-accept',

        # Common cookie banner text-based selectors
        'button:has-text("Accept")',
        'button:has-text("Accept All")',
        'button:has-text("Accept all cookies")',
        'button:has-text("I Accept")',
        'button:has-text("OK")',
        'button:has-text("Agree")',
        'button:has-text("Continue")',

        # OneTrust (common cookie management platform)
        '#onetrust-accept-btn-handler',
        '.onetrust-accept-btn-handler',
        '.ot-sdk-show-settings',

        # Cookiebot selectors
        '#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll',
        '.CybotCookiebotDialogBodyButton',

        # Other common patterns
        '[data-testid*="cookie"][data-testid*="accept"]',
        '[data-cy*="cookie"][data-cy*="accept"]',
        '.cookie-banner button',
        '.cookie-consent button',
        '.gdpr-banner button',

        # Irish Life specific (might exist)
        '.irishlife-cookie-accept',
        '#irishlife-cookie-banner button',
    ]

    print("Attempting to handle cookie consent...")

    # Wait a moment for any cookie banner to appear
    await page.wait_for_timeout(2000)

    # Try each selector
    for selector in cookie_selectors:
        print(selector)
        try:
            # Check if element exists and is visible
            element = await page.query_selector(selector)
            if element:
                is_visible = await element.is_visible()
                if is_visible:
                    print(f"Found cookie consent button with selector: {selector}")
                    await element.click()
                    print("Cookie consent accepted!")
                    await page.wait_for_timeout(1000)  # Wait for banner to disappear
                    return True
        except Exception as e:
            # Continue trying other selectors
            continue

    # If no specific cookie button found, try to dismiss any modal/overlay
    try:
        # Look for any modal overlay or backdrop
        overlay_selectors = [
            '.modal-backdrop',
            '.overlay',
            '.cookie-overlay',
            '.modal-overlay',
            '[role="dialog"]',
            '.dialog-backdrop'
        ]

        for overlay_selector in overlay_selectors:
            overlay = await page.query_selector(overlay_selector)
            if overlay and await overlay.is_visible():
                print(f"Found overlay: {overlay_selector}")
                # Try to click outside the modal or find a close button
                close_buttons = await page.query_selector_all(
                    'button[aria-label*="close"], .close, .modal-close, [data-dismiss="modal"]')
                if close_buttons:
                    await close_buttons[0].click()
                    print("Closed overlay/modal")
                    await page.wait_for_timeout(1000)
                    return True
    except Exception as e:
        pass

    # Last resort: try pressing Escape key to dismiss any modal
    try:
        await page.keyboard.press('Escape')
        await page.wait_for_timeout(1000)
        print("Attempted to dismiss with Escape key")
    except Exception as e:
        pass

    print("No cookie consent banner found or unable to handle it")
    return False


async def debug_page_content(page):
    """
    Debug function to understand what's on the page
    """
    try:
        # Get page title
        title = await page.title()
        print(f"Page title: {title}")

        # Check for common form elements
        selects = await page.query_selector_all('select')
        inputs = await page.query_selector_all('input')
        buttons = await page.query_selector_all('button')

        print(f"Found {len(selects)} select elements")
        print(f"Found {len(inputs)} input elements")
        print(f"Found {len(buttons)} button elements")

        # Look for any form containers
        forms = await page.query_selector_all('form')
        print(f"Found {len(forms)} form elements")

        # Check for dropdowns that might not be select elements
        divs_with_dropdown = await page.query_selector_all(
            'div[class*="dropdown"], div[class*="select"], div[role="combobox"]')
        print(f"Found {len(divs_with_dropdown)} potential dropdown div elements")

        # Look for any elements that might contain "fund" or "document"
        fund_elements = await page.query_selector_all('*:has-text("fund"), *:has-text("Fund")')
        doc_elements = await page.query_selector_all('*:has-text("document"), *:has-text("Document")')
        print(f"Found {len(fund_elements)} elements mentioning 'fund'")
        print(f"Found {len(doc_elements)} elements mentioning 'document'")

        # Check if we're on the right page
        url = page.url
        print(f"Current URL: {url}")

    except Exception as e:
        print(f"Debug error: {str(e)}")


async def find_mui_dropdowns(page):
    """
    Find Material-UI dropdown components with reduced timeouts
    """
    dropdowns = []

    # Strategy 1: Look for MUI Select components with shorter timeout
    try:
        print("Looking for MUI Select components...")

        # Try with a shorter timeout first
        try:
            await page.wait_for_selector('.MuiSelect-select, .MuiSelect-root', timeout=5000)
        except:
            print("Initial MUI selector wait timed out, continuing with search...")

        # Find all MUI select elements
        mui_selectors = [
            '.MuiSelect-select',
            '.MuiSelect-root',
            'div[role="button"][aria-haspopup="listbox"]',
            '.MuiInputBase-root .MuiSelect-select',
            '.MuiOutlinedInput-root .MuiSelect-select',
            'div[aria-haspopup="listbox"]',
            '.MuiFormControl-root .MuiSelect-select'
        ]

        for selector in mui_selectors:
            try:
                elements = await page.query_selector_all(selector)
                if elements:
                    print(f"Found {len(elements)} MUI elements with selector: {selector}")
                    # Filter for visible and enabled elements
                    clickable_elements = []
                    for element in elements:
                        try:
                            is_visible = await element.is_visible()
                            is_disabled = await element.get_attribute('aria-disabled')
                            if is_visible and is_disabled != 'true':
                                clickable_elements.append(element)
                        except:
                            # If we can't check visibility, include it anyway
                            clickable_elements.append(element)

                    if clickable_elements:
                        print(f"Found {len(clickable_elements)} clickable MUI dropdowns")
                        return clickable_elements
            except Exception as e:
                print(f"Error with selector {selector}: {str(e)}")
                continue

    except Exception as e:
        print(f"Error finding MUI selects: {str(e)}")

    # Strategy 2: Look for elements containing the SVG dropdown arrow
    try:
        print("Looking for elements with MUI dropdown arrows...")
        svg_containers = await page.query_selector_all('svg.MuiSvgIcon-root.MuiSelect-icon')
        if svg_containers:
            print(f"Found {len(svg_containers)} SVG dropdown arrows")
            # Get the parent clickable elements
            for svg in svg_containers:
                try:
                    # Go up the DOM to find the clickable container
                    parent = await svg.evaluate_handle(
                        'el => el.closest("[role=button], .MuiSelect-select, .MuiInputBase-root, .MuiFormControl-root")')
                    if parent:
                        dropdowns.append(parent.as_element())
                except:
                    continue

            if dropdowns:
                print(f"Found {len(dropdowns)} dropdown containers from SVG arrows")
                return dropdowns

    except Exception as e:
        print(f"Error finding SVG arrows: {str(e)}")

    # Strategy 3: Generic search for any clickable elements that might be dropdowns
    try:
        print("Looking for any potential dropdown elements...")
        potential_selectors = [
            'div[role="button"]',
            'div[aria-haspopup]',
            'div[aria-expanded]',
            '.MuiInputBase-root',
            '.MuiFormControl-root div[role="button"]'
        ]

        for selector in potential_selectors:
            try:
                elements = await page.query_selector_all(selector)
                if elements:
                    print(f"Found {len(elements)} elements with selector: {selector}")
                    # Check if any contain select-related classes or attributes
                    select_related = []
                    for element in elements:
                        try:
                            class_name = await element.get_attribute('class') or ''
                            aria_haspopup = await element.get_attribute('aria-haspopup') or ''
                            if ('select' in class_name.lower() or
                                    'listbox' in aria_haspopup.lower() or
                                    'dropdown' in class_name.lower()):
                                select_related.append(element)
                        except:
                            continue

                    if select_related:
                        print(f"Found {len(select_related)} select-related elements")
                        return select_related
            except:
                continue

    except Exception as e:
        print(f"Error in generic dropdown search: {str(e)}")

    return dropdowns


async def click_mui_dropdown(page, dropdown_element):
    """
    Click a Material-UI dropdown element
    """
    try:
        # Make sure element is visible and enabled
        await dropdown_element.wait_for_element_state('visible')
        await dropdown_element.scroll_into_view_if_needed()

        # Click the dropdown
        await dropdown_element.click()

        # Wait for the dropdown menu to appear
        await page.wait_for_selector('.MuiPaper-root, .MuiMenu-paper, ul[role="listbox"]', timeout=5000)
        print("Dropdown menu opened successfully")
        return True

    except Exception as e:
        print(f"Error clicking dropdown: {str(e)}")
        return False


async def select_mui_option(page, option_text=None, option_index=None):
    """
    Select an option from an open MUI dropdown
    """
    try:
        # Wait for options to be visible
        await page.wait_for_selector('li[role="option"], .MuiMenuItem-root', timeout=5000)

        # Get all available options
        options = await page.query_selector_all('li[role="option"], .MuiMenuItem-root')

        if not options:
            print("No options found in dropdown")
            return False

        print(f"Found {len(options)} options in dropdown")

        # If option_text is provided, find matching option
        if option_text:
            for option in options:
                text = await option.text_content()
                if text and option_text.lower() in text.lower():
                    await option.click()
                    print(f"Selected option: {text}")
                    return True

        # If option_index is provided, select by index
        elif option_index is not None and 0 <= option_index < len(options):
            option = options[option_index]
            text = await option.text_content()
            await option.click()
            print(f"Selected option by index {option_index}: {text}")
            return True

        # Default: select first option
        else:
            option = options[0]
            text = await option.text_content()
            await option.click()
            print(f"Selected first option: {text}")
            return True

    except Exception as e:
        print(f"Error selecting option: {str(e)}")
        return False


async def get_irish_life_document(fund_type=None, fund_name=None, document_type=None):
    """
    Automate the Irish Life KID form to retrieve documents

    Args:
        fund_type (str): The fund type to select (optional - will list options if not provided)
        fund_name (str): The fund name to select (optional - will list options if not provided)
        document_type (str): The document type to select (optional - will list options if not provided)
    """

    async with async_playwright() as p:
        # Launch browser (set headless=False to see the browser in action)
        browser = await p.chromium.launch(executable_path=r"C:\Users\bstebbing\Documents\chrome-win\chrome.exe",headless=False)
        page = await browser.new_page()

        try:
            # Navigate to the page
            print("Navigating to Irish Life KID page...")
            await page.goto("https://www.irishlife.ie/investments/key-information-documents/")

            # Wait for the page to load
            #await page.wait_for_load_state('networkidle')
            await page.wait_for_timeout(4000)

            # Handle cookie consent banner
            print("Checking for cookie consent banner...")
            await handle_cookie_consent(page)

            # Wait for page to fully load after cookie consent
            print("Waiting 10 seconds for page to fully load...")
            await page.wait_for_timeout(10000)  # Give time for React components to render

            # Debug: Check what's on the page
            print("Debugging page content...")
            await debug_page_content(page)

            # Try to find MUI dropdown components with timeout handling
            print("Looking for dropdown components...")
            dropdowns = []
            try:
                dropdowns = await find_mui_dropdowns(page)
                print(f"Found {len(dropdowns)} MUI dropdown menus")
            except Exception as dropdown_error:
                print(f"Error finding dropdowns: {str(dropdown_error)}")
                print("Taking screenshot for debugging...")
                await page.screenshot(path="dropdown_search_error.png")
                # Don't return here, continue with debugging

            if not dropdowns:
                print("No dropdown elements found using MUI detection.")
                print("Taking a comprehensive screenshot for manual inspection...")
                await page.screenshot(path="page_content_screenshot.png", full_page=True)

                # Try to get the page HTML for inspection
                try:
                    page_content = await page.content()
                    with open("page_source.html", "w", encoding="utf-8") as f:
                        f.write(page_content)
                    print("Page HTML saved as page_source.html")
                except Exception as e:
                    print(f"Could not save page source: {str(e)}")

                # Try one more alternative approach - look for ANY clickable divs
                print("Trying alternative approach - looking for any clickable elements...")
                try:
                    all_clickable = await page.query_selector_all('div[role="button"], button, .clickable, [onclick]')
                    print(f"Found {len(all_clickable)} total clickable elements")

                    if all_clickable:
                        print("Sample of clickable elements found:")
                        for i, element in enumerate(all_clickable[:10]):  # Show first 10
                            try:
                                tag_name = await element.evaluate('el => el.tagName')
                                class_name = await element.get_attribute('class') or 'no-class'
                                role = await element.get_attribute('role') or 'no-role'
                                text = await element.text_content()
                                text = text[:50] + "..." if text and len(text) > 50 else text
                                print(f"  {i + 1}. {tag_name} - class: {class_name[:50]} - role: {role} - text: {text}")
                            except:
                                print(f"  {i + 1}. Could not inspect element")
                except Exception as e:
                    print(f"Error in alternative search: {str(e)}")

                print("Script completed with debugging information.")
                return

            # Process each dropdown sequentially
            for i in range(min(3, len(dropdowns))):  # Limit to first 3 dropdowns
                print(f"\n--- Processing Dropdown {i + 1} ---")

                # Re-find the dropdown element to avoid stale references
                try:
                    current_dropdowns = await find_mui_dropdowns(page)
                    if i < len(current_dropdowns):
                        dropdown = current_dropdowns[i]
                        print(f"Refreshed reference for dropdown {i + 1}")
                    else:
                        print(f"Could not find dropdown {i + 1} after refresh")
                        continue
                except Exception as e:
                    print(f"Error refreshing dropdown {i + 1}: {str(e)}")
                    continue

                # Click to open the dropdown with improved error handling
                dropdown_opened = False
                try:
                    # Make sure element is visible and attached
                    await dropdown.wait_for_element_state('attached', timeout=5000)
                    await dropdown.scroll_into_view_if_needed()

                    # Click the dropdown
                    await dropdown.click()

                    # Wait for the dropdown menu to appear with multiple possible selectors
                    menu_selectors = [
                        '.MuiPaper-root',
                        '.MuiMenu-paper',
                        'ul[role="listbox"]',
                        '.MuiList-root',
                        '[role="presentation"] ul'
                    ]

                    menu_found = False
                    for selector in menu_selectors:
                        try:
                            await page.wait_for_selector(selector, timeout=3000)
                            print(f"Dropdown menu opened successfully (found: {selector})")
                            menu_found = True
                            dropdown_opened = True
                            break
                        except:
                            continue

                    if not menu_found:
                        print("Dropdown menu selectors not found, but continuing...")
                        dropdown_opened = True  # Try to continue anyway

                except Exception as e:
                    print(f"Error clicking dropdown {i + 1}: {str(e)}")
                    # Try alternative click methods
                    try:
                        print("Trying alternative click method...")
                        await dropdown.click(force=True)
                        await page.wait_for_timeout(2000)
                        dropdown_opened = True
                    except Exception as e2:
                        print(f"Alternative click also failed: {str(e2)}")
                        continue

                if dropdown_opened:
                    # Get all available options with multiple selectors
                    await page.wait_for_timeout(1000)  # Wait for options to render

                    option_selectors = [
                        'li[role="option"]',
                        '.MuiMenuItem-root',
                        '.MuiList-root li',
                        'ul[role="listbox"] li'
                    ]

                    options = []
                    for selector in option_selectors:
                        try:
                            found_options = await page.query_selector_all(selector)
                            if found_options:
                                print(f"Found {len(found_options)} options with selector: {selector}")
                                options = found_options
                                break
                        except:
                            continue

                    if options:
                        print(f"Available options in dropdown {i + 1}:")
                        option_texts = []
                        for j, option in enumerate(options):
                            try:
                                text = await option.text_content()
                                if text and text.strip():
                                    option_texts.append(text.strip())
                                    print(f"  {j + 1}. {text.strip()}")
                            except:
                                print(f"  {j + 1}. Could not read option text")

                        # Interactive selection
                        if option_texts:
                            choice = input(f"\nEnter the number of your choice for dropdown {i + 1}: ")
                            try:
                                choice_index = int(choice) - 1
                                if 0 <= choice_index < len(options):
                                    selected_option = options[choice_index]
                                    await selected_option.click()
                                    selected_text = await selected_option.text_content()
                                    print(f"Selected: {selected_text}")
                                else:
                                    print("Invalid choice, selecting first option")
                                    await options[0].click()
                                    first_text = await options[0].text_content()
                                    print(f"Selected: {first_text}")
                            except ValueError:
                                print("Invalid input, selecting first option")
                                await options[0].click()
                                first_text = await options[0].text_content()
                                print(f"Selected: {first_text}")
                            except Exception as e:
                                print(f"Error selecting option: {str(e)}")
                        else:
                            print(f"No valid options found in dropdown {i + 1}")
                    else:
                        print(f"No options found in dropdown {i + 1}")
                        # Try to close any open dropdown by clicking elsewhere
                        await page.click('body')
                else:
                    print(f"Failed to open dropdown {i + 1}")

                # Wait between dropdowns for any dynamic loading
                await page.wait_for_timeout(3000)

            # After all dropdowns are filled, look for submit/download buttons
            print("\n--- Looking for submit or download options ---")

            # Look for submit buttons
            submit_selectors = [
                'button[type="submit"]',
                'input[type="submit"]',
                'button:has-text("Submit")',
                'button:has-text("Search")',
                'button:has-text("Download")',
                'button:has-text("Get Document")',
                '.MuiButton-root:has-text("Submit")',
                '.MuiButton-root:has-text("Search")',
                '.MuiButton-root:has-text("Download")'
            ]

            submit_button = None
            for selector in submit_selectors:
                try:
                    button = await page.query_selector(selector)
                    if button and await button.is_visible():
                        submit_button = button
                        print(f"Found submit button with selector: {selector}")
                        break
                except:
                    continue

            if submit_button:
                print("Clicking submit button...")
                await submit_button.click()
                await page.wait_for_timeout(5000)

                # Look for download links or new content
                download_links = await page.query_selector_all('a[href*=".pdf"], a[download], a:has-text("Download")')
                if download_links:
                    print(f"Found {len(download_links)} download links:")
                    for i, link in enumerate(download_links):
                        href = await link.get_attribute('href')
                        text = await link.text_content()
                        print(f"  {i + 1}. {text.strip()} - {href}")
                else:
                    print("No download links found after submit")
            else:
                print("No submit button found")

                # Maybe the form auto-submits or shows results immediately
                await page.wait_for_timeout(3000)

                download_links = await page.query_selector_all('a[href*=":blob"], a[download]')

                if download_links:
                    print(f"Found {len(download_links)} download links without submit:")
                    for i, link in enumerate(download_links):
                        href = await link.get_attribute('href')
                        text = await link.text_content()
                        print(f"  {i + 1}. {text.strip()} - {href}")

                captured_requests = []

                def request_handler(request):
                    captured_requests.append({
                        "url": request.url,
                        "method": request.method,
                        "resource_type": request.resource_type,
                        "headers": request.headers
                    })

                page.on("request", request_handler)

                view_pdf_buttons_locator = page.get_by_role("button", name="View PDF")

                #print(view_pdf_buttons_locator)

                for button in await view_pdf_buttons_locator.all():
                    await button.click()

                    print("Capturing requests for " + str(3000))
                    page.wait_for_timeout(3000)

                    # 4. Log all captured requests
                    print(f"\n--- All Requests Captured After Click ({len(captured_requests)} total) ---")
                    if not captured_requests:
                        print("No new requests were captured in the specified time after the click.")
                    else:
                        for i, req in enumerate(captured_requests):
                            if str(req['url']).startswith("https://apps.irishlife.ie/myonlineservices/KidQueryApi"):
                                print(str(req['url']))

        except Exception as e:
            print(f"An error occurred: {str(e)}")
            await page.screenshot(path="error_screenshot.png")
            print("Screenshot saved as error_screenshot.png")

        finally:
            await browser.close()


# Function to run with specific parameters
async def get_document_automated(fund_type_value, fund_name_value, document_type_value):
    """
    Run the script with predefined values (no user interaction)
    """
    await get_irish_life_document(fund_type_value, fund_name_value, document_type_value)


# Main execution
if __name__ == "__main__":
    # Interactive mode - will prompt user for choices
    asyncio.run(get_irish_life_document())

    # Automated mode example (uncomment and modify values as needed):
    # asyncio.run(get_document_automated("pension", "fund_name_value", "kid"))