"""
Antigravity Omni-Browser CLI v3.0 (Multi-Profile & Multi-Agent Safe Edition)
Giao diện dòng lệnh điều khiển song song nhiều Chrome Profile & nhiều Agent an toàn:
- Tab riêng theo --agent / ANTIGRAVITY_AGENT_ID (không đè tab người dùng hay agent khác)
- Hàng đợi tự chờ FIFO khi cùng profile bận (silent tối đa 2 tab; normal độc quyền 1 agent)
- Tự động gỡ Chrome Debugger (cdp_detach) khi release để chống tràn RAM / Aw, Snap!
"""

import argparse
import sys
import json
import base64
import os
import urllib.request
import urllib.error

sys.stdout.reconfigure(encoding="utf-8")

BRIDGE_HTTP_URL = "http://127.0.0.1:8766"


def call_http(path: str, payload: dict | None = None, timeout: int = 135):
    url = f"{BRIDGE_HTTP_URL}{path}"
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    else:
        req = urllib.request.Request(url, method="GET")

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8")
            return json.loads(body)
        except Exception:
            return {"status": "error", "error": f"HTTP {e.code}: {e.reason}"}
    except urllib.error.URLError as e:
        print(f"[-] Lỗi kết nối tới Bridge Server ({BRIDGE_HTTP_URL}): {e}")
        print("    Vui lòng đảm bảo server đang chạy: profile_scanner.py --ensure-bridge")
        sys.exit(1)
    except Exception as e:
        print(f"[-] Lỗi: {e}")
        sys.exit(1)


def call_bridge(action_dict: dict, args=None, timeout: int = 135):
    payload = dict(action_dict)
    if args is not None:
        if getattr(args, "profile", None) and "profile" not in payload:
            payload["profile"] = args.profile
        if getattr(args, "agent", None) and "agent_id" not in payload:
            payload["agent_id"] = args.agent
        if getattr(args, "mode", None) and "mode" not in payload:
            payload["mode"] = args.mode
        if getattr(args, "tab", None) is not None and "tabId" not in payload:
            payload["tabId"] = args.tab
        if getattr(args, "wait_timeout", None) is not None and "wait_timeout" not in payload:
            payload["wait_timeout"] = args.wait_timeout
        if getattr(args, "ttl", None) is not None and "ttl" not in payload:
            payload["ttl"] = args.ttl
        timeout = max(timeout, int(getattr(args, "wait_timeout", 120)) + 20)
    return call_http("/action", payload=payload, timeout=timeout)


def get_profiles_list():
    try:
        with urllib.request.urlopen(f"{BRIDGE_HTTP_URL}/profiles", timeout=3) as resp:
            return json.loads(resp.read().decode("utf-8")).get("profiles", [])
    except Exception:
        return []


def check_status():
    try:
        with urllib.request.urlopen(f"{BRIDGE_HTTP_URL}/status", timeout=3) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def main():
    parser = argparse.ArgumentParser(description="Antigravity Omni-Browser CLI v3.0 — Đa Profile & Đa Agent An Toàn")
    parser.add_argument("--profile", "-p", type=str, default=None, help="Tên hoặc mã Profile (vd: 67, 54, USER)")
    parser.add_argument("--agent", "-a", type=str, default=os.environ.get("ANTIGRAVITY_AGENT_ID"), help="ID riêng của Agent để mở tab độc lập & xếp hàng đợi FIFO (vd: qa_bot, yt_upload)")
    parser.add_argument("--mode", "-m", choices=["silent", "normal"], default="silent", help="silent (tab nền/chuột ẩn, tối đa 2 agent) hoặc normal (độc quyền 1 agent, focus cửa sổ)")
    parser.add_argument("--tab", type=int, default=None, help="Chỉ định tabId cụ thể (tự kiểm tra quyền sở hữu tab)")
    parser.add_argument("--wait-timeout", type=int, default=120, help="Thời gian tối đa (giây) chờ hàng đợi FIFO khi profile bận (mặc định 120s)")
    parser.add_argument("--ttl", type=int, default=120, help="Thời gian tự động nhả khóa nếu agent treo/im lặng (mặc định 120s)")
    subparsers = parser.add_subparsers(dest="command", help="Lệnh hành động")

    # status / profiles / locks
    subparsers.add_parser("status", help="Kiểm tra trạng thái Bridge v3.0 và các Chrome Profiles")
    subparsers.add_parser("profiles", help="Liệt kê các Chrome Profile đang kết nối trực tuyến")
    subparsers.add_parser("locks", help="Xem danh sách Agent đang giữ khóa tab & hàng đợi chờ trên từng Profile")

    # acquire / release (Multi-Agent Session)
    p_acq = subparsers.add_parser("acquire", help="Đăng ký phiên Agent (tự chờ hàng đợi nếu bận & mở tab riêng không đè tab cũ)")
    p_acq.add_argument("--url", type=str, default=None, help="URL mở sẵn trong tab riêng của Agent")
    p_acq.add_argument("--new-tab", action="store_true", help="Ép mở thêm tab mới kể cả khi Agent đã có tab")

    p_rel = subparsers.add_parser("release", help="Nhả khóa phiên Agent, tự động gỡ Chrome Debugger (chống Aw, Snap!) và đánh thức Agent đang chờ")
    p_rel.add_argument("--close-tab", action="store_true", help="Đóng luôn tab riêng của Agent sau khi làm xong")

    # open-tab / close-tab / detach
    p_open = subparsers.add_parser("open-tab", help="Mở một tab mới (mặc định mở nền không cướp focus khi mode=silent)")
    p_open.add_argument("url", nargs="?", default="about:blank", help="URL cần mở")

    subparsers.add_parser("close-tab", help="Đóng tab (tự gỡ Chrome Debugger trước khi đóng)")

    p_det = subparsers.add_parser("detach", help="Gỡ thanh 'started debugging this browser' khỏi tab để giải phóng RAM")
    p_det.add_argument("--all", action="store_true", help="Gỡ debugger khỏi toàn bộ các tab đang gắn trên profile")

    # goto / navigate
    p_goto = subparsers.add_parser("goto", help="Điều hướng tới một trang web (khi có --agent sẽ tự mở tab riêng)")
    p_goto.add_argument("url", type=str, help="Địa chỉ URL")
    p_goto.add_argument("--timeout", type=int, default=30, help="Thời gian chờ tải trang")

    # click
    p_click = subparsers.add_parser("click", help="Bấm vào một nút hoặc phần tử trên web")
    p_click.add_argument("selector", nargs="?", default=None, help="CSS/XPath Selector")
    p_click.add_argument("--text", "-t", type=str, default=None, help="Tìm theo chữ hiển thị")

    # type
    p_type = subparsers.add_parser("type", help="Nhập văn bản vào ô input hoặc textarea")
    p_type.add_argument("selector", type=str, help="Selector của ô nhập")
    p_type.add_argument("text", type=str, help="Văn bản cần gõ")
    p_type.add_argument("--clear", action="store_true", help="Xóa nội dung cũ trước khi gõ")
    p_type.add_argument("--enter", action="store_true", help="Bấm Enter sau khi gõ")

    # upload
    p_upload = subparsers.add_parser("upload", help="Tải file từ máy tính lên trang web")
    p_upload.add_argument("selector", type=str, help="Selector của ô input file")
    p_upload.add_argument("file_path", type=str, help="Đường dẫn file trên máy tính cần upload")

    # eval
    p_eval = subparsers.add_parser("eval", help="Chạy một đoạn mã JavaScript trong trang web")
    p_eval.add_argument("code", type=str, help="Mã JavaScript cần thực thi")

    # screenshot
    p_screen = subparsers.add_parser("screenshot", help="Chụp ảnh màn hình tab (Silent CDP không cướp màn hình)")
    p_screen.add_argument("--out", "-o", type=str, default="screenshot.png", help="Đường dẫn lưu file ảnh")
    p_screen.add_argument("--keep-debugger", action="store_true", help="Giữ kết nối CDP debugger sau khi chụp (mặc định tự gỡ nếu không có phiên --agent)")

    # dom
    p_dom = subparsers.add_parser("dom", help="Đọc cấu trúc DOM, text hoặc các nút bấm trên trang")
    p_dom.add_argument("--selector", "-s", type=str, default=None, help="Selector cụ thể cần trích xuất")

    # scroll
    p_scroll = subparsers.add_parser("scroll", help="Cuộn trang web")
    p_scroll.add_argument("--direction", "-d", choices=["up", "down"], default="down", help="Hướng cuộn")
    p_scroll.add_argument("--amount", "-n", type=int, default=500, help="Khoảng cách cuộn (pixels)")

    # logs / tabs / download
    subparsers.add_parser("logs", help="Lấy danh sách lỗi console để debug")
    subparsers.add_parser("tabs", help="Xem danh sách tất cả các tab đang mở (kèm nhãn Agent sở hữu)")

    p_down = subparsers.add_parser("download", help="Tải một file về máy")
    p_down.add_argument("url", type=str, help="URL file cần tải")
    p_down.add_argument("--filename", type=str, default=None, help="Tên file lưu")

    args = parser.parse_args()

    if args.command == "status":
        st = check_status()
        if not st:
            print("[-] Bridge Server chưa chạy! Chạy lệnh: profile_scanner.py --ensure-bridge")
        elif st.get("extension_connected"):
            ls = st.get("locks_summary") or {}
            print(f"[+] 🟢 BRIDGE v{st.get('version', '?')} — {len(st.get('active_profiles', []))} profile trực tuyến | Active Agents: {ls.get('active_sessions', 0)} | Waiting: {ls.get('waiting_agents', 0)}")
            for p in st.get("active_profiles", []):
                print(f"    • Profile: '{p}'")
        else:
            print(f"[+] 🟡 BRIDGE SERVER v{st.get('version', '?')}: Đang chạy, chưa thấy Profile Chrome nào kết nối.")

    elif args.command == "profiles":
        profs = get_profiles_list()
        print(f"[+] Danh sách Profiles đang sẵn sàng ({len(profs)} profiles):")
        for idx, p in enumerate(profs, 1):
            print(f"    [{idx}] '{p}'")

    elif args.command == "locks":
        res = call_http("/locks", timeout=5)
        if res.get("status") != "ok":
            print(f"[-] Lỗi đọc locks: {res.get('error')}")
            sys.exit(1)
        profs = res.get("profiles") or {}
        limits = res.get("limits") or {}
        print(f"[+] 🔒 TRẠNG THÁI KHÓA & HÀNG ĐỢI (Bridge v{res.get('version')} | silent max={limits.get('max_concurrent_silent')} | normal max={limits.get('max_concurrent_normal')}):")
        if not profs:
            print("    (Trống — hiện chưa có Agent nào đang giữ khóa)")
        for pname, state in profs.items():
            print(f"  • Profile '{pname}':")
            for a in state.get("active", []):
                print(f"      🟢 ACTIVE  | agent='{a['agent_id']}' | mode={a['mode']} | tab=#{a['tabId']} | idle={a['idle_sec']}s/{a['ttl']}s")
            for w in state.get("waiting", []):
                print(f"      ⏳ WAITING | #{w['position']} agent='{w['agent_id']}' | mode={w['mode']} | waited={w['wait_sec']}s")

    elif args.command == "acquire":
        if not args.agent:
            print("[-] Cần truyền --agent <tên_agent> (hoặc đặt biến môi trường ANTIGRAVITY_AGENT_ID) khi gọi acquire!")
            sys.exit(1)
        res = call_http("/session/acquire", payload={
            "profile": args.profile,
            "agent_id": args.agent,
            "mode": args.mode,
            "url": args.url,
            "new_tab": args.new_tab,
            "wait_timeout": args.wait_timeout,
            "ttl": args.ttl,
        }, timeout=max(30, args.wait_timeout + 20))
        if res.get("status") == "ok":
            print(f"[+] 🔒 [{res.get('profile')}] Agent '{args.agent}' đã nhận Tab riêng #{res.get('tabId')} (mode={res.get('mode')}, waited={res.get('waited_sec')}s, reused={res.get('reused_tab')})")
        else:
            print(f"[-] Thất bại ({res.get('code', 'ERROR')}): {res.get('error')}")
            sys.exit(1)

    elif args.command == "release":
        if not args.agent:
            print("[-] Cần truyền --agent <tên_agent> khi gọi release!")
            sys.exit(1)
        res = call_http("/session/release", payload={
            "profile": args.profile,
            "agent_id": args.agent,
            "close_tab": args.close_tab,
            "detach": True,
        }, timeout=15)
        if res.get("status") == "ok":
            print(f"[+] 🔓 [{res.get('profile', args.profile or 'all')}] Đã nhả khóa Agent '{args.agent}' (released={res.get('released')}, tab=#{res.get('tabId')}, close_tab={args.close_tab}, detached={res.get('detached')})")
        else:
            print(f"[-] Thất bại: {res.get('error')}")
            sys.exit(1)

    elif args.command == "open-tab":
        res = call_bridge({"action": "open_tab", "url": args.url, "active": (args.mode == "normal")}, args=args)
        if res.get("status") == "ok":
            print(f"[+] [{res.get('profile')}] Đã mở tab mới #{res.get('tabId')} (active={res.get('active')}): {res.get('url')}")
        else:
            print(f"[-] Thất bại: {res.get('error')}")
            sys.exit(1)

    elif args.command == "close-tab":
        res = call_bridge({"action": "close_tab"}, args=args)
        if res.get("status") == "ok":
            print(f"[+] [{res.get('profile')}] Đã đóng tab #{res.get('closedTabId')} (detached={res.get('detached', True)})")
        else:
            print(f"[-] Thất bại: {res.get('error')}")
            sys.exit(1)

    elif args.command == "detach":
        res = call_bridge({"action": "cdp_detach", "all": args.all}, args=args)
        if res.get("status") == "ok":
            print(f"[+] [{res.get('profile')}] Đã gỡ Chrome Debugger: {res.get('detachedAll') or res.get('detached')}")
        else:
            print(f"[-] Thất bại: {res.get('error')}")
            sys.exit(1)

    elif args.command == "goto":
        target = f" [Profile: {args.profile}]" if args.profile else ""
        ag = f" [Agent: {args.agent}]" if args.agent else ""
        print(f"[*] Đang điều hướng tới: {args.url}{target}{ag} ...")
        res = call_bridge({"action": "navigate", "url": args.url, "timeout": args.timeout, "active": (args.mode == "normal")}, args=args)
        if res.get("status") == "ok":
            print(f"[+] [{res.get('profile')}] Tab #{res.get('tabId')} tải thành công! Tiêu đề: {res.get('title')}")
        else:
            print(f"[-] Thất bại ({res.get('code', 'ERROR')}): {res.get('error')}")
            sys.exit(1)

    elif args.command == "click":
        target = f" [Profile: {args.profile}]" if args.profile else ""
        print(f"[*] Đang bấm vào phần tử: {args.selector or args.text}{target} ...")
        res = call_bridge({"action": "click", "selector": args.selector, "text": args.text}, args=args)
        if res.get("status") == "ok":
            print(f"[+] [{res.get('profile')}] Tab #{res.get('tabId')} bấm thành công vào <{res.get('tagName')}>: '{str(res.get('text', '')).strip()}'")
        else:
            print(f"[-] Thất bại ({res.get('code', 'ERROR')}): {res.get('error')}")
            sys.exit(1)

    elif args.command == "type":
        target = f" [Profile: {args.profile}]" if args.profile else ""
        print(f"[*] Đang gõ văn bản vào '{args.selector}'{target} ...")
        res = call_bridge({
            "action": "type",
            "selector": args.selector,
            "value": args.text,
            "clear": args.clear,
            "press_enter": args.enter,
        }, args=args)
        if res.get("status") == "ok":
            print(f"[+] [{res.get('profile')}] Tab #{res.get('tabId')} đã nhập nội dung thành công!")
        else:
            print(f"[-] Thất bại ({res.get('code', 'ERROR')}): {res.get('error')}")
            sys.exit(1)

    elif args.command == "upload":
        if not os.path.exists(args.file_path):
            print(f"[-] Không tìm thấy file: {args.file_path}")
            sys.exit(1)
        target = f" [Profile: {args.profile}]" if args.profile else ""
        print(f"[*] Đang upload file '{args.file_path}' vào '{args.selector}'{target} ...")
        res = call_bridge({
            "action": "upload_file",
            "selector": args.selector,
            "filePath": os.path.abspath(args.file_path),
        }, args=args)
        if res.get("status") == "ok":
            print(f"[+] [{res.get('profile')}] Upload thành công! Tên: {res.get('fileName')}, Dung lượng: {res.get('fileSize')} bytes")
        else:
            print(f"[-] Thất bại ({res.get('code', 'ERROR')}): {res.get('error')}")
            sys.exit(1)

    elif args.command == "eval":
        res = call_bridge({"action": "eval", "code": args.code}, args=args)
        if res.get("status") == "ok":
            print(f"[+] [{res.get('profile')}] Kết quả thực thi:\n{res.get('result')}")
        else:
            print(f"[-] Lỗi JavaScript ({res.get('code', 'ERROR')}): {res.get('error')}")
            sys.exit(1)

    elif args.command == "screenshot":
        res = call_bridge({
            "action": "screenshot",
            "focus": (args.mode == "normal"),
            "detach_after": (not args.keep_debugger and args.agent is None),
            "format": "jpeg" if str(args.out).lower().endswith((".jpg", ".jpeg")) else "png",
        }, args=args)
        if res.get("status") == "ok" and res.get("screenshot"):
            data_url = res["screenshot"]
            _, encoded = data_url.split(",", 1)
            img_data = base64.b64decode(encoded)
            with open(args.out, "wb") as f:
                f.write(img_data)
            print(f"[+] [{res.get('profile')}] Tab #{res.get('tabId')} ({res.get('method', args.mode)}) Đã lưu ảnh tại: {os.path.abspath(args.out)}")
        else:
            print(f"[-] Thất bại ({res.get('code', 'ERROR')}): {res.get('error')}")
            sys.exit(1)

    elif args.command == "dom":
        res = call_bridge({"action": "read_dom", "selector": args.selector}, args=args)
        if res.get("status") == "ok":
            if args.selector:
                print(f"[+] [{res.get('profile')}] Text: {res.get('text')}")
            else:
                print(f"[+] [{res.get('profile')}] Tiêu đề: {res.get('title')}")
                print(f"[+] URL: {res.get('url')}")
                print(f"\n[+] Các nút bấm ({len(res.get('buttons', []))} nút):")
                for idx, b in enumerate(res.get("buttons", [])[:15], 1):
                    print(f"    [{idx}] {b}")
                print(f"\n[+] Các ô nhập ({len(res.get('inputs', []))} ô):")
                for idx, inp in enumerate(res.get("inputs", [])[:10], 1):
                    print(f"    [{idx}] type='{inp.get('type')}', placeholder='{inp.get('placeholder')}'")
        else:
            print(f"[-] Thất bại ({res.get('code', 'ERROR')}): {res.get('error')}")
            sys.exit(1)

    elif args.command == "scroll":
        res = call_bridge({
            "action": "scroll",
            "direction": args.direction,
            "y": args.amount if args.direction == "down" else -args.amount,
        }, args=args)
        if res.get("status") == "ok":
            print(f"[+] [{res.get('profile')}] Đã cuộn trang thành công (Vị trí: Y={res.get('scrollY')})")
        else:
            print(f"[-] Thất bại ({res.get('code', 'ERROR')}): {res.get('error')}")
            sys.exit(1)

    elif args.command == "logs":
        res = call_bridge({"action": "get_console_logs"}, args=args)
        if res.get("status") == "ok":
            logs = res.get("logs", [])
            print(f"[+] [{res.get('profile')}] Tổng cộng: {len(logs)} logs")
            for l in logs:
                level_badge = "❌ ERROR" if l.get("level") == "error" else ("⚠️ WARN" if l.get("level") == "warn" else "ℹ️ LOG")
                print(f"  {level_badge} | {l.get('text')}")
        else:
            print(f"[-] Thất bại: {res.get('error')}")
            sys.exit(1)

    elif args.command == "tabs":
        res = call_bridge({"action": "get_tabs"}, args=args)
        if res.get("status") == "ok":
            tabs = res.get("tabs", [])
            print(f"[+] [{res.get('profile')}] Các tab đang mở ({len(tabs)} tabs):")
            for t in tabs:
                active_flag = " ⭐ [ACTIVE]" if t.get("active") else ""
                owner_flag = f" 🔒 [AGENT: {t.get('owner_agent')}]" if t.get("owner_agent") else ""
                print(f"  • Tab #{t.get('id')}: {t.get('title')} ({t.get('url')}){active_flag}{owner_flag}")
        else:
            print(f"[-] Thất bại: {res.get('error')}")
            sys.exit(1)

    elif args.command == "download":
        res = call_bridge({"action": "download", "url": args.url, "filename": args.filename}, args=args)
        if res.get("status") == "ok":
            print(f"[+] [{res.get('profile')}] Đã bắt đầu tải file! Download ID: {res.get('downloadId')}")
        else:
            print(f"[-] Thất bại: {res.get('error')}")
            sys.exit(1)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
