#!/usr/bin/env python3
"""Long-polling Telegram bot daemon for instant button/menu responses.

Runs as a background process started from an agent exec session, which is
what gives it the egress proxy and credential substitution it needs.
A one-minute watchdog cron restarts it if it dies (for example after a
VM replacement). State and locking are shared with sync_news.py.
"""
import importlib.util, json, threading, time, traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sync_news", HERE / "sync_news.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)

HEARTBEAT = HERE / "daemon_heartbeat.json"

def qom_loop():
    qom_path = Path.home() / "workspace/qom-news/qom_relay.py"
    spec_q = importlib.util.spec_from_file_location("qom_relay", qom_path)
    qom = importlib.util.module_from_spec(spec_q)
    spec_q.loader.exec_module(qom)
    while True:
        try:
            qom.run_once()
        except Exception:
            traceback.print_exc()
        # Align runs to :01/:11/:21... so the hourly voice build
        # starts ~1 min after the hour instead of up to 10 min late
        # (user 2026-12-30: publish within ~5 min of the hour).
        now = time.time()
        nxt = (int(now) // 600 + 1) * 600 + 60
        time.sleep(max(30, nxt - now))

def main():
    import fcntl
    lock = open(HERE / ".daemon.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("another daemon already running; exiting", flush=True)
        return
    print("daemon started", flush=True)
    threading.Thread(target=qom_loop, daemon=True).start()
    def qom_bot_loop():
        import sys
        sys.path.insert(0, str(Path.home() / "workspace/qom-news"))
        import qom_bot
        qom_bot.run_forever()
    threading.Thread(target=qom_bot_loop, daemon=True).start()
    while True:
        try:
            sync.acquire_lock()
            try:
                seen, seen_audio, offset = sync.load_state()
                applied, offset = sync.process_callbacks(None, offset, poll_timeout=25)
                sync.save_state(seen, seen_audio, offset)
            finally:
                sync.release_lock()
            HEARTBEAT.write_text(json.dumps(
                {"time": time.time(), "offset": offset, "applied": applied},
                ensure_ascii=False))
            if applied:
                print("applied", applied, flush=True)
        except Exception:
            traceback.print_exc()
            time.sleep(5)

if __name__ == "__main__":
    main()
