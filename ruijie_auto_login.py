#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
锐捷（Ruijie）Web Portal / ePortal 自动登录脚本
兼容：Windows 7 + Python 3.7+
依赖：selenium（唯一第三方依赖）
"""

import base64
import json
import os
import random
import sys
import time
from typing import Dict, Optional, Tuple

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

PORTAL_ENTRY = "http://1.1.1.1"
CONFIG_FILE = "config.dat"
MAX_RETRY = 3
RETRY_INTERVAL = 5
WAIT_SECONDS = 20
POST_CLICK_WAIT = 8


# -----------------------------
# 配置文件（内置混淆 + base64）
# -----------------------------
def _xor_bytes(data: bytes, key: bytes) -> bytes:
    return bytes([data[i] ^ key[i % len(key)] for i in range(len(data))])


def save_config(username: str, password: str, path: str = CONFIG_FILE) -> None:
    payload = {
        "username": username,
        "password": password,
        "ts": int(time.time()),
    }
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    # 固定盐 + 随机前缀混淆（轻量级，不是强加密）
    key = b"ruijie_win7_portal_key"
    mixed = _xor_bytes(raw, key)
    prefix = bytes([random.randint(1, 255) for _ in range(4)])
    blob = prefix + mixed
    enc = base64.b64encode(blob)
    with open(path, "wb") as f:
        f.write(enc)


def load_config(path: str = CONFIG_FILE) -> Optional[Dict[str, str]]:
    if not os.path.exists(path):
        return None
    try:
        with open(path, "rb") as f:
            enc = f.read().strip()
        blob = base64.b64decode(enc)
        if len(blob) < 5:
            return None
        mixed = blob[4:]  # 去掉随机前缀
        key = b"ruijie_win7_portal_key"
        raw = _xor_bytes(mixed, key)
        data = json.loads(raw.decode("utf-8", errors="ignore"))
        username = data.get("username", "").strip()
        password = data.get("password", "")
        if not username or not password:
            return None
        return {"username": username, "password": password}
    except Exception:
        return None


# -----------------------------
# 浏览器与驱动检测
# -----------------------------
def find_executable(candidates) -> Optional[str]:
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def find_driver_file(names) -> Optional[str]:
    # 优先当前目录（便于双击运行）
    for name in names:
        here = os.path.join(os.getcwd(), name)
        if os.path.exists(here):
            return here

    # 再查 PATH
    path_env = os.environ.get("PATH", "")
    for folder in path_env.split(os.pathsep):
        folder = folder.strip('" ')
        if not folder:
            continue
        for name in names:
            full = os.path.join(folder, name)
            if os.path.exists(full):
                return full

    return None


def build_webdriver() -> Tuple[webdriver.Remote, str]:
    chrome_candidates = [
        r"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
        r"C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
    ]
    edge_candidates = [
        r"C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
        r"C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
    ]

    chrome_bin = find_executable(chrome_candidates)
    edge_bin = find_executable(edge_candidates)

    chrome_driver = find_driver_file(["chromedriver.exe", "chromedriver"])
    edge_driver = find_driver_file(["msedgedriver.exe", "msedgedriver"])

    if chrome_bin and chrome_driver:
        options = webdriver.ChromeOptions()
        options.binary_location = chrome_bin
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-infobars")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        service = webdriver.chrome.service.Service(executable_path=chrome_driver)
        return webdriver.Chrome(service=service, options=options), "Chrome"

    if edge_bin and edge_driver:
        options = webdriver.EdgeOptions()
        options.binary_location = edge_bin
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        service = webdriver.edge.service.Service(executable_path=edge_driver)
        return webdriver.Edge(service=service, options=options), "Edge"

    # 未找到可用组合：给出下载提示（中国网络环境友好）
    msg = (
        "未检测到可用的浏览器驱动（chromedriver/msedgedriver）或浏览器本体。\n"
        "请先安装 Chrome 或 Edge Chromium，并下载匹配版本驱动后放到脚本同目录。\n\n"
        "常用下载地址：\n"
        "1) ChromeDriver（国内镜像）: https://registry.npmmirror.com/binary.html?path=chromedriver/\n"
        "2) Chrome for Testing 官方: https://googlechromelabs.github.io/chrome-for-testing/\n"
        "3) Edge WebDriver 官方: https://developer.microsoft.com/microsoft-edge/tools/webdriver/\n"
    )
    raise RuntimeError(msg)


# -----------------------------
# 页面元素定位策略
# -----------------------------
def find_input_by_keywords(driver, keywords, input_type=None):
    elems = driver.find_elements(By.XPATH, "//input")
    for e in elems:
        try:
            et = (e.get_attribute("type") or "").lower()
            eid = (e.get_attribute("id") or "").lower()
            ename = (e.get_attribute("name") or "").lower()
            eplaceholder = (e.get_attribute("placeholder") or "").lower()
            joined = " ".join([eid, ename, eplaceholder])

            if input_type and et != input_type:
                continue
            if any(k in joined for k in keywords):
                return e
        except Exception:
            continue
    return None


def locate_login_fields(driver):
    # 用户名输入框：name/id 包含 user/account/name
    user_keywords = ["user", "account", "name", "username", "userid"]
    # 密码输入框：name/id 包含 pass/pwd
    pass_keywords = ["pass", "pwd", "password"]

    username_elem = find_input_by_keywords(driver, user_keywords)
    password_elem = find_input_by_keywords(driver, pass_keywords, input_type="password")

    # Fallback 1：第一个 text/email/tel 作为用户名
    if username_elem is None:
        for xpath in [
            "//input[@type='text']",
            "//input[@type='email']",
            "//input[@type='tel']",
            "(//input)[1]",
        ]:
            els = driver.find_elements(By.XPATH, xpath)
            if els:
                username_elem = els[0]
                break

    # Fallback 2：任何 password
    if password_elem is None:
        els = driver.find_elements(By.XPATH, "//input[@type='password']")
        if els:
            password_elem = els[0]

    return username_elem, password_elem


def click_login_button(driver) -> bool:
    # 策略 1：button
    buttons = driver.find_elements(By.XPATH, "//button")
    for btn in buttons:
        txt = (btn.text or "").strip().lower()
        try:
            if txt in ("登录", "login") or ("登录" in txt) or ("login" in txt):
                btn.click()
                return True
        except Exception:
            continue

    # 策略 2：input[type=submit]
    submits = driver.find_elements(By.XPATH, "//input[@type='submit']")
    for s in submits:
        try:
            s.click()
            return True
        except Exception:
            continue

    # 策略 3：文本包含“登录 / login”的可点击元素
    for xpath in [
        "//*[contains(text(),'登录')]",
        "//*[contains(translate(text(),'LOGIN','login'),'login')]",
        "//*[@value='登录' or contains(translate(@value,'LOGIN','login'),'login')]",
    ]:
        els = driver.find_elements(By.XPATH, xpath)
        for e in els:
            try:
                e.click()
                return True
            except Exception:
                continue

    # 最后兜底：尝试回车提交
    try:
        pwd = find_input_by_keywords(driver, ["pass", "pwd", "password"], input_type="password")
        if pwd:
            pwd.submit()
            return True
    except Exception:
        pass

    return False


def detect_login_success(driver, before_url: str) -> bool:
    """
    登录后等待 8 秒再检测。
    成功判据（任一满足）：
    1) URL 不再包含常见 portal/login 关键字，且与登录前 URL 不同。
    2) 页面出现“注销/下线/logout/success/成功”等字样。
    3) 页面不再存在密码框。
    """
    time.sleep(POST_CLICK_WAIT)

    current_url = (driver.current_url or "").lower()
    before_url_l = (before_url or "").lower()

    portal_keywords = ["portal", "eportal", "login", "inter_index", "a79.htm", "1.1.1.1"]
    if current_url != before_url_l and not any(k in current_url for k in portal_keywords):
        return True

    try:
        src = (driver.page_source or "").lower()
        success_words = ["注销", "下线", "logout", "success", "认证成功", "已连接", "在线"]
        if any(w in src for w in success_words):
            return True
    except Exception:
        pass

    try:
        pwds = driver.find_elements(By.XPATH, "//input[@type='password']")
        if not pwds:
            return True
    except Exception:
        pass

    return False


def fill_and_submit(driver, username: str, password: str) -> bool:
    username_elem, password_elem = locate_login_fields(driver)
    if not username_elem or not password_elem:
        print("[错误] 未找到用户名或密码输入框，请检查门户页面结构是否变化。")
        return False

    try:
        username_elem.clear()
        username_elem.send_keys(username)
        password_elem.clear()
        password_elem.send_keys(password)
    except Exception as e:
        print("[错误] 输入账号密码失败：{}".format(e))
        return False

    if not click_login_button(driver):
        print("[错误] 未找到可用的登录按钮。")
        return False

    return True


def ensure_portal_loaded(driver):
    driver.get(PORTAL_ENTRY)
    wait = WebDriverWait(driver, WAIT_SECONDS)

    # 等待页面可交互：有 input 出现即可
    wait.until(lambda d: len(d.find_elements(By.XPATH, "//input")) > 0)

    # 尝试再等一会儿，让跳转到认证页更稳定
    time.sleep(2)


def input_credentials_interactive() -> Tuple[str, str]:
    print("首次运行：请录入锐捷认证账号。")
    username = input("请输入账号：").strip()
    password = input("请输入密码：").strip()
    if not username or not password:
        raise ValueError("账号或密码不能为空。")
    return username, password


def do_login_flow(driver, username: str, password: str) -> bool:
    before_url = driver.current_url
    if not fill_and_submit(driver, username, password):
        return False
    return detect_login_success(driver, before_url)


def main():
    print("=" * 60)
    print("Ruijie Web Portal/ePortal 自动登录（Windows 7 兼容版）")
    print("=" * 60)

    driver = None
    try:
        driver, browser_name = build_webdriver()
        driver.set_page_load_timeout(30)
        print("[信息] 已启动浏览器：{}".format(browser_name))

        ensure_portal_loaded(driver)

        creds = load_config(CONFIG_FILE)
        if creds is None:
            username, password = input_credentials_interactive()
            print("[信息] 正在执行首次登录并保存配置...")
            # 首次运行也走重试机制
            success = False
            for i in range(1, MAX_RETRY + 1):
                print("[尝试] 第 {}/{} 次登录...".format(i, MAX_RETRY))
                if do_login_flow(driver, username, password):
                    success = True
                    break
                if i < MAX_RETRY:
                    print("[提示] 登录失败，{} 秒后重试...".format(RETRY_INTERVAL))
                    time.sleep(RETRY_INTERVAL)
                    ensure_portal_loaded(driver)

            if success:
                save_config(username, password, CONFIG_FILE)
                print("[成功] 认证成功，账号信息已保存到 {}".format(CONFIG_FILE))
                time.sleep(1)
                return
            else:
                print("[失败] 连续 3 次登录失败，请检查账号密码或网络环境。")
                return

        # 后续运行：自动读取配置
        username = creds["username"]
        password = creds["password"]
        print("[信息] 已读取保存的账号：{}".format(username))

        success = False
        for i in range(1, MAX_RETRY + 1):
            print("[尝试] 第 {}/{} 次登录...".format(i, MAX_RETRY))
            if do_login_flow(driver, username, password):
                success = True
                break
            if i < MAX_RETRY:
                print("[提示] 登录失败，{} 秒后重试...".format(RETRY_INTERVAL))
                time.sleep(RETRY_INTERVAL)
                ensure_portal_loaded(driver)

        if success:
            print("[成功] 认证成功")
            time.sleep(1)
        else:
            print("[失败] 连续 3 次登录失败，请检查账号、驱动版本、portal 页面是否改版。")

    except RuntimeError as e:
        print("[错误] {}".format(e))
    except TimeoutException:
        print("[错误] 页面加载超时，请确认已连接校园网/企业内网，且可访问 http://1.1.1.1")
    except WebDriverException as e:
        print("[错误] 浏览器驱动异常：{}".format(e))
        print("[提示] 请确认浏览器版本与驱动版本一致。")
    except Exception as e:
        print("[错误] 程序异常：{}".format(e))
    finally:
        if driver is not None:
            try:
                driver.quit()
                print("[信息] 浏览器已自动关闭。")
            except Exception:
                pass


if __name__ == "__main__":
    main()
