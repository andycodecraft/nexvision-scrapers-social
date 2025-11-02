import json
import os
import random
import tempfile
import time
import zipfile

from lxml import etree
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver import ChromeOptions, Remote
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait

STEP_DELAY = 3
MAX_TIMEOUT = 30
JS_DROP_FILE = """
    var k = arguments,
        d = k[0],
        g = k[1],
        c = k[2],
        m = d.ownerDocument || document;
    for (var e = 0;;) {
        var f = d.getBoundingClientRect(),
            b = f.left + (g || (f.width / 2)),
            a = f.top + (c || (f.height / 2)),
            h = m.elementFromPoint(b, a);
        if (h && d.contains(h)) {
            break
        }
        if (++e > 1) {
            var j = new Error('Element not interactable');
            j.code = 15;
            throw j
        }
        d.scrollIntoView({
            behavior: 'instant',
            block: 'center',
            inline: 'center'
        })
    }
    var l = m.createElement('INPUT');
    l.setAttribute('type', 'file');
    l.setAttribute('multiple', '');
    l.setAttribute('style', 'position:fixed;z-index:2147483647;left:0;top:0;');
    l.onchange = function(q) {
        l.parentElement.removeChild(l);
        q.stopPropagation();
        var r = {
            constructor: DataTransfer,
            effectAllowed: 'all',
            dropEffect: 'none',
            types: ['Files'],
            files: l.files,
            setData: function u() {},
            getData: function o() {},
            clearData: function s() {},
            setDragImage: function i() {}
        };
        if (window.DataTransferItemList) {
            r.items = Object.setPrototypeOf(Array.prototype.map.call(l.files, function(x) {
                return {
                    constructor: DataTransferItem,
                    kind: 'file',
                    type: x.type,
                    getAsFile: function v() {
                        return x
                    },
                    getAsString: function y(A) {
                        var z = new FileReader();
                        z.onload = function(B) {
                            A(B.target.result)
                        };
                        z.readAsText(x)
                    },
                    webkitGetAsEntry: function w() {
                        return {
                            constructor: FileSystemFileEntry,
                            name: x.name,
                            fullPath: '/' + x.name,
                            isFile: true,
                            isDirectory: false,
                            file: function z(A) {
                                A(x)
                            }
                        }
                    }
                }
            }), {
                constructor: DataTransferItemList,
                add: function t() {},
                clear: function p() {},
                remove: function n() {}
            })
        } ['dragenter', 'dragover', 'drop'].forEach(function(v) {
            var w = m.createEvent('DragEvent');
            w.initMouseEvent(v, true, true, m.defaultView, 0, 0, 0, b, a, false, false, false, false, 0, null);
            Object.setPrototypeOf(w, null);
            w.dataTransfer = r;
            Object.setPrototypeOf(w, DragEvent.prototype);
            h.dispatchEvent(w)
        })
    };
    m.documentElement.appendChild(l);
    l.getBoundingClientRect();
    return l
"""
PROXY_PLUGIN_MANIFEST = """
    {
        "version": "1.0.0",
        "manifest_version": 2,
        "name": "Chrome Proxy",
        "permissions": [
            "proxy",
            "tabs",
            "unlimitedStorage",
            "storage",
            "<all_urls>",
            "webRequest",
            "webRequestBlocking"
        ],
        "background": {
            "scripts": ["background.js"]
        },
        "minimum_chrome_version":"22.0.0"
    }
"""
PROXY_PLUGIN_BACKGROUND = """

    var host = "%s";
    var port = %s;
    var username = "%s";
    var password = "%s";

    if (host && port) {
        var config = {
            mode: "fixed_servers",
            rules: {
                singleProxy: {
                    scheme: "http",
                    host: host,
                    port: parseInt(port)
                },
                bypassList: ["localhost"]
            }
        };
        chrome.proxy.settings.set({value: config, scope: "regular"}, function() {});

        if (username && password) {
            function callbackFn(details) {
                return {
                    authCredentials: {
                        username: username,
                        password: password
                    }
                };
            }
            chrome.webRequest.onAuthRequired.addListener(
                callbackFn,
                {urls: ["<all_urls>"]},
                ['blocking']
            );
        }
    }
"""


def random_delay(min_p, max_p=None):
    if max_p is None:
        max_p = min_p * 2
    if min_p <= max_p and max_p > 0:
        time.sleep(random.uniform(min_p, max_p))


class AnyEc:
    """Use with WebDriverWait to combine expected_conditions
    in an OR.
    """

    def __init__(self, *args):
        self.ecs = args

    def __call__(self, driver):
        for fn in self.ecs:
            try:
                if fn(driver):
                    return True
            except Exception:
                pass


class SeleniumDriver(Remote):
    def __init__(self):
        # general options
        chrome_options = ChromeOptions()
        chrome_options.set_capability(
            "goog:loggingPrefs", {"performance": "ALL", "browser": "ALL"}
        )
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--user-data-dir=/mnt/user-data-dir")

        # initialize driver
        super().__init__(
            "http://127.0.0.1:4444/wd/hub",
            desired_capabilities=chrome_options.to_capabilities(),
        )
        # preventing detection:
        # https://stackoverflow.com/questions/53039551/selenium-webdriver-modifying-navigator-webdriver-flag-to-prevent-selenium-detec
        # https://stackoverflow.com/questions/33225947/can-a-website-detect-when-you-are-using-selenium-with-chromedriver
        self._execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {
                "source": """
                    Object.defineProperty(window, 'navigator', {
                        value: new Proxy(navigator, {
                        has: (target, key) => (key === 'webdriver' ? false : key in target),
                        get: (target, key) =>
                            key === 'webdriver'
                            ? undefined
                            : typeof target[key] === 'function'
                            ? target[key].bind(target)
                            : target[key]
                        })
                    })
                    """
            },
        )

    def _execute_cdp_cmd(self, cmd, params={}):
        resource = "/session/%s/chromium/send_command_and_get_result" % self.session_id
        url = self.command_executor._url + resource
        body = json.dumps({"cmd": cmd, "params": params})
        response = self.command_executor._request("POST", url, body)
        return response.get("value")

    def wait_for_complete_load(self, timeout=MAX_TIMEOUT):
        try:
            WebDriverWait(self, timeout).until(
                lambda self: self.execute_script("return document.readyState")
                == "complete"
            )
            return True
        except Exception:
            return False

    def check_if_complete_load(self):
        return self.execute_script("return document.readyState") == "complete"

    def wait_for_element_located(self, xpaths, timeout=MAX_TIMEOUT):
        if type(xpaths) != list:
            return self.wait_for_element_located([xpaths], timeout=timeout)
        try:
            WebDriverWait(self, timeout).until(
                AnyEc(
                    *[
                        EC.presence_of_element_located((By.XPATH, xpath))
                        for xpath in xpaths
                    ]
                )
            )
            return True
        except Exception:
            return False

    def wait_for_element_visible(self, xpaths, timeout=MAX_TIMEOUT):
        if type(xpaths) != list:
            return self.wait_for_element_visible([xpaths], timeout=timeout)
        try:
            WebDriverWait(self, timeout).until(
                AnyEc(
                    *[
                        EC.visibility_of_element_located((By.XPATH, xpath))
                        for xpath in xpaths
                    ]
                )
            )
            return True
        except Exception:
            return False

    def wait_for_element_clickable(self, xpaths, timeout=MAX_TIMEOUT):
        if type(xpaths) != list:
            return self.wait_for_element_clickable([xpaths], timeout=timeout)
        try:
            WebDriverWait(self, timeout).until(
                AnyEc(
                    *[EC.element_to_be_clickable((By.XPATH, xpath)) for xpath in xpaths]
                )
            )
            return True
        except Exception:
            return False

    def move_to_element(self, xpath, timeout=MAX_TIMEOUT):
        # wait for element
        if timeout > 0:
            self.wait_for_element_located(xpath, timeout=timeout)
        random_delay(STEP_DELAY)
        element = self.find_element(By.XPATH, xpath)
        self.execute_script("arguments[0].scrollIntoView();", element)

    def click_element(self, xpath, timeout=MAX_TIMEOUT):
        # wait for element
        if timeout > 0:
            self.wait_for_element_clickable(xpath, timeout=timeout)
        random_delay(STEP_DELAY)
        # click element
        result = False
        for element in self.find_elements(By.XPATH, xpath):
            try:
                element.click()
                result = True
            except Exception:
                pass
        return result

    def select_element(self, xpath, values, timeout=MAX_TIMEOUT):
        if type(values) != list:
            return self.select_element(xpath, [values], timeout=timeout)
        random_delay(STEP_DELAY)
        # wait for element
        if timeout > 0:
            self.wait_for_element_located(xpath, timeout=timeout)
        # select element
        result = False
        element = self.find_element(By.XPATH, xpath)
        for option in element.find_elements(By.TAG_NAME, "option"):
            if option.get_attribute("value") in values:
                option.click()
                result = True
        return result

    def check_element_if_located(self, xpaths):
        if type(xpaths) == list:
            if len(xpaths) == 0:
                return False
            elif len(xpaths) == 1:
                return self.check_element_if_located(xpaths[0])
            else:
                return self.check_element_if_located(
                    xpaths[0]
                ) or self.check_element_if_located(xpaths[1:])
        try:
            self.find_element(By.XPATH, xpaths)
            return True
        except NoSuchElementException:
            return False

    def fill_element(self, xpath, text, delay=0, timeout=MAX_TIMEOUT):
        # wait for element
        if timeout > 0:
            self.wait_for_element_located(xpath, timeout=timeout)
        random_delay(STEP_DELAY)
        # fill element
        for element in self.find_elements(By.XPATH, xpath):
            try:
                # clear input
                while len(element.get_attribute("value")):
                    random_delay(delay)
                    element.send_keys(Keys.DELETE)
                    element.send_keys(Keys.BACKSPACE)
                # fill input
                random_delay(delay)
                element.send_keys(text)
                # for letter in text:
                #     random_delay(delay)
                #     element.send_keys(letter)
            except Exception:
                pass

    def get_xpath_value(self, xpath):
        dom = etree.HTML(self.page_source)
        result = dom.xpath(xpath)[0]
        return result

    # https://gist.github.com/florentbr/349b1ab024ca9f3de56e6bf8af2ac69e
    def drag_and_drop_file(self, xpath, filePath, timeout=MAX_TIMEOUT):
        # wait for element
        if timeout > 0:
            self.wait_for_element_visible(xpath, timeout=timeout)
        random_delay(STEP_DELAY)
        dropTarget = self.find_element(By.XPATH, xpath)
        isLocal = not self._is_remote or "127.0.0.1" in self.command_executor._url
        # ensure files are present, and upload to the remote server if session is remote
        path = filePath if isLocal else dropTarget._upload(filePath)
        # drop file
        file_input = self.execute_script(JS_DROP_FILE, dropTarget, 0, 0)
        file_input._execute("sendKeysToElement", {"value": [path], "text": path})
