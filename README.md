# Ruijie（锐捷）Web Portal / ePortal 一键自动登录（Windows 7）

本项目提供一个 **双击即可运行** 的 Python 脚本：`ruijie_auto_login.py`。  
目标是：

- 打开浏览器并访问 `http://1.1.1.1`
- 自动完成锐捷认证登录
- 成功后自动关闭浏览器
- 首次输入账号密码后，后续自动登录
- 登录失败自动重试，最多 3 次

---

## 1. 原理说明（小白可读）

很多学校/单位的锐捷认证页面并不是一个“纯静态网页”，而是可能包含：

- JavaScript 动态参数
- AJAX 异步请求
- 动态 token / 加密字段

所以本脚本 **不使用 requests/curl/BeautifulSoup**，而是使用 Selenium 驱动真实浏览器（Chrome 或 Edge Chromium）完成操作。这样最接近你平时手动打开网页登录的方式，兼容性更高。

脚本主要流程：

1. 启动浏览器 → 打开 `http://1.1.1.1`
2. 自动等待页面跳转到认证页
3. 自动定位账号框/密码框/登录按钮
4. 填入账号密码并点击登录
5. 等待 8 秒判断登录结果
6. 失败则 5 秒后重试，最多 3 次
7. 成功后提示“认证成功”并关闭浏览器

---

## 2. 文件说明

- `ruijie_auto_login.py`：主程序（双击运行这个）
- `config.dat`：首次运行后自动生成，用于保存账号密码（base64 + 混淆）

> 注意：`config.dat` 是“轻量混淆”，不是军用级加密。请仅在自己的个人电脑使用。

---

## 3. 安装 Python（Windows 7）

> 建议使用 **Python 3.7.x**（Windows 7 兼容性最好）。

### 步骤

1. 打开浏览器访问 Python 官网下载页（若官网慢，可用国内镜像/网盘安装包）。
2. 下载 Windows 版本安装程序（建议 3.7.x）。
3. 双击安装时，**务必勾选**：`Add Python to PATH`。
4. 安装完成后，按 `Win + R`，输入 `cmd` 打开命令行。
5. 输入下面命令检查：

```bat
python --version
```

若显示类似 `Python 3.7.x`，说明安装成功。

---

## 4. 安装 selenium（唯一依赖）

打开命令行，执行：

```bat
pip install selenium
```

如果网络较慢，可使用国内源（临时）：

```bat
pip install selenium -i https://pypi.tuna.tsinghua.edu.cn/simple
```

安装完成后可验证：

```bat
python -c "import selenium; print(selenium.__version__)"
```

---

## 5. 下载浏览器驱动（非常关键）

脚本必须找到浏览器驱动，才能自动化操作浏览器。

## 5.1 先确认你使用哪个浏览器

- Chrome：需要 `chromedriver.exe`
- Edge Chromium：需要 `msedgedriver.exe`

## 5.2 查看浏览器版本

- Chrome：右上角菜单 → 帮助 → 关于 Google Chrome
- Edge：右上角菜单 → 帮助和反馈 → 关于 Microsoft Edge

记下主版本号（例如 124、125）。

## 5.3 下载对应驱动

### Chrome 驱动

- 国内镜像（推荐）：
  - https://registry.npmmirror.com/binary.html?path=chromedriver/
- 官方：
  - https://googlechromelabs.github.io/chrome-for-testing/

### Edge 驱动

- 官方：
  - https://developer.microsoft.com/microsoft-edge/tools/webdriver/

## 5.4 放置驱动

把 `chromedriver.exe` 或 `msedgedriver.exe` 放到和脚本同一目录，例如：

```text
D:\ruijie-login\
  ├─ ruijie_auto_login.py
  ├─ chromedriver.exe
```

> 脚本会优先在当前目录查找驱动，其次查找系统 PATH。

---

## 6. 首次运行教程（一步一步）

1. 确保你电脑已经连接到需要认证的网络环境。
2. 双击 `ruijie_auto_login.py`。
3. 脚本会自动打开浏览器并访问 `http://1.1.1.1`。
4. 首次运行会在控制台提示输入：
   - 账号
   - 密码
5. 输入后回车，脚本会自动尝试登录。
6. 成功后会提示：
   - `认证成功`
   - 并自动保存账号到 `config.dat`
7. 浏览器会自动关闭。

---

## 7. 以后自动登录说明

从第二次开始：

1. 双击 `ruijie_auto_login.py`
2. 脚本自动读取 `config.dat`
3. 自动填账号密码并登录
4. 成功后自动关闭浏览器

无需再次手动输入账号密码。

---

## 8. 登录失败自动重试机制

程序内置重试逻辑：

- 每次登录后等待 8 秒检测是否成功
- 若失败，等待 5 秒后重试
- 最多重试 3 次
- 第 3 次仍失败则提示失败并退出

适合网络波动或页面偶发超时的场景。

---

## 9. 常见错误排查（非常实用）

## 问题 1：提示找不到 chromedriver/msedgedriver

原因：驱动不在脚本目录，或未加入 PATH。  
处理：把驱动 `.exe` 直接放到脚本同目录最省事。

## 问题 2：提示驱动版本不匹配

原因：浏览器升级了，但驱动没升级。  
处理：重新下载与浏览器主版本一致的驱动。

## 问题 3：页面打开超时

原因：未接入内网、`1.1.1.1` 不可达、网络阻断。  
处理：先手动浏览器访问 `http://1.1.1.1` 测试连通性。

## 问题 4：能打开页面但找不到输入框/登录按钮

原因：你单位的 portal 页面结构和通用规则不同。  
处理：可把页面截图/HTML 发给技术人员，补充新的定位规则。

## 问题 5：首次保存后想换账号

处理：删除 `config.dat`，再次运行脚本，按提示输入新账号。

---

## 10. Windows 7 注意事项

1. 建议 Python 3.7.x。
2. 建议使用较稳定的 Chrome/Edge 版本，避免过新版本在 Win7 上兼容性问题。
3. 若系统缺少运行库（如 VC++），浏览器或驱动可能无法启动，需要先安装系统运行库。
4. 关闭过于激进的安全软件拦截，避免阻止驱动拉起浏览器。
5. 建议把项目放在英文路径（如 `D:\ruijie-login`），减少路径编码问题。

---

## 11. 运行方式（最终）

最简步骤：

1. 安装 Python 3.7+
2. `pip install selenium`
3. 下载并放好 `chromedriver.exe` / `msedgedriver.exe`
4. 双击 `ruijie_auto_login.py`

完成。
