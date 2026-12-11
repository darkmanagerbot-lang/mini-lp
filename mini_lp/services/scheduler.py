import threading, time, logging
log=logging.getLogger(__name__)

def start_scheduler(db):
    def loop():
        while True:
            try:
                now=time.time()
                for timer_id, peer, body, due, interval in db.timers_due(now):
                    # Повторяющиеся таймеры ограничены явным интервалом, не создают рассылку.
                    if interval and interval > 0:
                        db.update_timer(timer_id, now+interval, 1)
                    else:
                        db.update_timer(timer_id, due, 0)
                    # Таймеры отправляются только в тот чат, где их создал владелец.
                    from mini_lp.runtime import get_api
                    api=get_api()
                    if api:
                        api.messages.send(peer_id=int(peer), message=f"⏰ Таймер:\n{body}", random_id=0)
            except Exception:
                log.exception("Timer scheduler error")
            time.sleep(3)
    threading.Thread(target=loop, daemon=True, name="lp-timers").start()
