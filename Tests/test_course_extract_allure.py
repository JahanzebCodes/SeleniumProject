import pytest
import allure
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time


URLS = {
    "AiOps": "https://stage.alnafi.com/courses/diploma-in-artificial-intelligence-ops",
    "DCCS": "https://stage.alnafi.com/courses/diploma-in-cloud-cyber-security",
}



@pytest.fixture(scope="function")
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    d = webdriver.Chrome(options=options)
    yield d
    time.sleep(2)
    d.quit()


def wait_for(driver, by, locator, timeout=20):
    return WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((by, locator))
    )


def close_popup(driver, timeout=10):
    selector = (
        '#__nuxt > div > div.fixed.z-50.inset-0.flex.items-center.justify-center'
        r'.bg-\[\#0000006a\].backdrop-blur-\[2px\] > div > button'
    )
    try:
        btn = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
        )
        btn.click()
        allure.attach("Popup closed", name="Popup Status",
                      attachment_type=allure.attachment_type.TEXT)
    except Exception:
        allure.attach("No popup found", name="Popup Status",
                      attachment_type=allure.attachment_type.TEXT)


def take_screenshot(driver, name="screenshot"):
    allure.attach(driver.get_screenshot_as_png(), name=name,
                  attachment_type=allure.attachment_type.PNG)


def scrape_course(driver, url, label):
    with allure.step(f"Open URL: {url}"):
        driver.get(url)
        WebDriverWait(driver, 20).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        time.sleep(3)

    with allure.step("Close popup if present"):
        close_popup(driver)

    with allure.step("Extract course name"):
        name = None
        name_selectors = [
            (By.CSS_SELECTOR, "section h1"),                        
            (By.CSS_SELECTOR, "#__nuxt h1"),                          
            (By.XPATH, "//section//h1"),                             
            (By.XPATH, '//*[@id="__nuxt"]//section//div//h1'),      
        ]

        for by, sel in name_selectors:
            try:
                el = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((by, sel))
                )
                name = el.text.strip()
                if name:
                    allure.attach(f"Found via: {sel}\nName: {name}",
                                  name="Course Name",
                                  attachment_type=allure.attachment_type.TEXT)
                    break
            except Exception:
                continue

        if not name:
            take_screenshot(driver, name=f"{label} - Name Not Found")
            raise AssertionError(f"Could not find course name on page: {url}")

    with allure.step("Scroll to fee section"):
        try:
            fee_section = wait_for(driver, By.XPATH, '//*[@id="plans"]/div/div[2]')
            driver.execute_script(
                "arguments[0].scrollIntoView({behavior:'smooth',block:'center'});",
                fee_section
            )
            time.sleep(2)
        except Exception:
            allure.attach("Fee section #plans not found, trying to scroll down",
                          name="Fee Section Warning",
                          attachment_type=allure.attachment_type.TEXT)
            driver.execute_script("window.scrollBy(0, 800);")
            time.sleep(2)


    with allure.step("Extract fee cards"):
        course_fees = []
        for i in range(1, 5):
            try:
                fee_text = driver.find_element(
                    By.XPATH, f'//*[@id="plans"]/div/div[2]/div[{i}]/div/h1'
                ).text.strip()
                if fee_text:
                    course_fees.append(fee_text)
            except Exception as e:
                allure.attach(f"Fee card [{i}] not found: {e}",
                              name=f"Warning - Fee Card {i}",
                              attachment_type=allure.attachment_type.TEXT)

        allure.attach(
            "\n".join([f"Plan {i+1}: {f}" for i, f in enumerate(course_fees)]),
            name="Extracted Fees",
            attachment_type=allure.attachment_type.TEXT
        )

    take_screenshot(driver, name=f"{label} - Final State")
    return name, course_fees



@allure.epic("Al-Nafi Course Scraper")
@allure.feature("Course Fee Extraction")
class TestCourseScraping:

    @allure.story("AiOps Course")
    @allure.title("Scrape AiOps Course Name and Fees")
    @allure.severity(allure.severity_level.CRITICAL)
    
    def test_aiops_course(self, driver):
        label = "AiOps"
        name, fees = scrape_course(driver, URLS[label], label)

        with allure.step("Assert course name not empty"):
            assert name, "Course name should not be empty"

        with allure.step("Assert at least one fee plan found"):
            assert len(fees) > 0, "At least one fee plan should be present"

    @allure.story("DCCS Course")
    @allure.title("Scrape DCCS Course Name and Fees")
    @allure.severity(allure.severity_level.CRITICAL)

    def test_dccs_course(self, driver):
        label = "DCCS"
        name, fees = scrape_course(driver, URLS[label], label)

        with allure.step("Assert course name not empty"):
            assert name, "Course name should not be empty"

        with allure.step("Assert at least one fee plan found"):
            assert len(fees) > 0, "At least one fee plan should be present"