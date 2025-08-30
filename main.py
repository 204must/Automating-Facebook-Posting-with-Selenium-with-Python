from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import undetected_chromedriver as uc
import time
import sys
import traceback
import os
import pickle

def handle_verification(driver):
    """Handle Meta verification by checking for verification page elements with retries."""
    print("Checking for verification page...")
    max_attempts = 20  # Retry for up to ~100 seconds
    attempt = 1
    
    while attempt <= max_attempts:
        try:
            verification_input = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((
                    By.XPATH, 
                    "//input[@type='text' or @type='tel' or @name='code' or @id='approvals_code' or contains(@aria-label, 'code') or contains(@placeholder, 'code') or contains(@placeholder, 'Code')]"
                ))
            )
            print(f"Verification page detected on attempt {attempt}.")
            
            code = input("Enter the verification code sent to your email/phone (or press Enter to skip): ").strip()
            if not code:
                print("No code provided. Skipping verification.")
                return False
            
            verification_input.send_keys(code)
            
            try:
                submit_button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((
                        By.XPATH, 
                        "//button[@type='submit' or @name='submit' or contains(text(), 'Continue') or contains(text(), 'Submit') or contains(@aria-label, 'Continue') or contains(@value, 'Continue')]"
                    ))
                )
                submit_button.click()
                print("Verification code submitted. Waiting for page to process...")
                time.sleep(5)
                return True
            except:
                print("Failed to find or click submit button. Please complete verification manually.")
                return False
                
        except:
            print(f"Verification page not detected on attempt {attempt}/{max_attempts}. Retrying in 5 seconds...")
            time.sleep(5)
            attempt += 1
    
    print("No verification page found after multiple attempts. Proceeding to check for home page...")
    return True

def save_cookies(driver, path):
    """Save browser cookies to a file."""
    try:
        with open(path, 'wb') as file:
            pickle.dump(driver.get_cookies(), file)
        print(f"Cookies saved to {path}")
    except Exception as e:
        print(f"Failed to save cookies: {str(e)}")

def load_cookies(driver, path):
    """Load cookies from a file and add to the browser."""
    try:
        with open(path, 'rb') as file:
            cookies = pickle.load(file)
        for cookie in cookies:
            driver.add_cookie(cookie)
        print(f"Cookies loaded from {path}")
        return True
    except Exception as e:
        print(f"Failed to load cookies: {str(e)}")
        return False

def facebook_login_and_post(username, password):
    if not username or not password:
        print("Error: Username or password not provided. Please set FB_USERNAME and FB_PASSWORD environment variables.")
        return
    
    cookie_path = "cookies.pkl"
    driver = None
    print("Initializing undetected-chromedriver...")
    try:
        options = uc.ChromeOptions()
        options.add_argument("--disable-blink-features=AutomationControlled")
        driver = uc.Chrome(options=options, use_subprocess=True)
        print("undetected-chromedriver initialized successfully.")
    except Exception as e:
        print(f"Failed to initialize undetected-chromedriver: {str(e)}")
        print("Falling back to standard ChromeDriver...")
        try:
            from selenium import webdriver
            driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
            print("Standard ChromeDriver initialized successfully.")
        except Exception as e:
            print(f"Failed to initialize standard ChromeDriver: {str(e)}")
            print("Ensure Google Chrome is installed and updated. Exiting...")
            return
    
    try:
        # Navigate to Facebook to load cookies
        print("Navigating to Facebook to load cookies...")
        driver.get("https://www.facebook.com/")
        time.sleep(3)
        
        # Try loading cookies
        cookies_loaded = False
        if os.path.exists(cookie_path):
            cookies_loaded = load_cookies(driver, cookie_path)
            print("Refreshing page to apply cookies...")
            driver.get("https://www.facebook.com/")
            time.sleep(5)
        
        # Check if already logged in (cookies worked)
        try:
            WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.XPATH, "//div[@aria-label='Account']"))
            )
            print("Already logged in via cookies. Skipping login.")
        except:
            # Perform login if cookies didn't work or no cookies exist
            if not cookies_loaded:
                print("No valid cookies found. Performing manual login...")
                print("Entering login credentials...")
                username_field = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.ID, "email"))
                )
                password_field = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.ID, "pass"))
                )
                
                username_field.send_keys(username)
                password_field.send_keys(password)
                
                login_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.NAME, "login"))
                )
                login_button.click()
                
                print("Waiting for login to complete...")
                time.sleep(10)
                
                if not handle_verification(driver):
                    print("Verification failed or skipped. Browser will remain open for manual inspection.")
        
        # Check if login was successful
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, "//div[@aria-label='Account']"))
            )
            print("Login successful! Saving cookies...")
            save_cookies(driver, cookie_path)
            print("Searching for post creation field...")
            
            post_field = None
            while not post_field:
                try:
                    post_field = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//div[@role='button' and contains(text(), 'What')]"))
                    )
                    print("Post creation field found via XPATH.")
                except:
                    try:
                        post_field = WebDriverWait(driver, 5).until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, "div[role='button'][data-testid='react-composer-root']"))
                        )
                        print("Post creation field found via CSS selector.")
                    except:
                        print("Post creation field not yet found (possibly still loading or on non-home page). Retrying in 5 seconds...")
                        time.sleep(5)
                        continue
            
            try:
                post_field.click()
                
                text_area = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.XPATH, "//div[@data-testid='status-attachment-mentions-input']"))
                )
                print("Entering 'hello' in post text area...")
                text_area.send_keys("hello")
                
                post_button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, "//div[@aria-label='Post']"))
                )
                print("Clicking Post button...")
                post_button.click()
                
                time.sleep(3)
                print("Successfully posted 'hello'!")
                
            except Exception as e:
                print(f"Failed to create or submit post: {str(e)}. Keeping browser open for manual inspection.")
            
        except:
            print("Login failed or still on verification page. Please check credentials or complete verification manually.")
        
        print("Browser will remain open. Press Enter to close the browser...")
        try:
            input()
        except (EOFError, KeyboardInterrupt):
            print("Input interrupted. Closing browser...")
        
    except Exception as e:
        print(f"An error occurred during execution: {str(e)}")
        print(f"Stack trace:\n{traceback.format_exc()}")
        print("Browser will remain open. Press Enter to close the browser...")
        try:
            input()
        except (EOFError, KeyboardInterrupt):
            print("Input interrupted. Closing browser...")
    
    finally:
        if driver:
            driver.quit()

if __name__ == "__main__":
    try:
        USERNAME = os.getenv("FB_USERNAME", "USERNAME")
        PASSWORD = os.getenv("FB_PASSWORD", "PASSWORD")
        facebook_login_and_post(USERNAME, PASSWORD)
    except Exception as e:
        print(f"Error executing main function: {str(e)}")
        print(f"Stack trace:\n{traceback.format_exc()}")
        input("Press Enter to exit...")
