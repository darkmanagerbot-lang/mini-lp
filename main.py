import logging
import time
import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType

from mini_lp.config import VK_TOKEN
from mini_lp.database import Database
from mini_lp.handlers.router import dispatch
from mini_lp.services.scheduler import start_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("mini-lp")


def main():
    if not VK_TOKEN:
        raise RuntimeError("Добавь VK_TOKEN в переменные Railway.")
    db = Database()
    db.initialize()
    start_scheduler(db)

    session = vk_api.VkApi(token=VK_TOKEN)
    api = session.get_api()
    from mini_lp.runtime import set_api
    set_api(api)
    log.info("Mini LP запускается через User Long Poll")

    while True:
        try:
            longpoll = VkLongPoll(session)
            for event in longpoll.listen():
                # LP слушает только сообщения, отправленные владельцем аккаунта.
                if event.type != VkEventType.MESSAGE_NEW or not getattr(event, "from_me", False):
                    continue
                text = (event.text or "").strip()
                if not text:
                    continue
                peer_id = int(getattr(event, "peer_id", 0) or getattr(event, "user_id", 0))
                if not peer_id:
                    continue
                prefix = db.get_prefix(peer_id)
                if not text.startswith(prefix):
                    continue
                raw = text[len(prefix):].strip()
                if not raw:
                    continue
                try:
                    answer = dispatch(raw, peer_id, api, db, event)
                    if answer:
                        api.messages.send(peer_id=peer_id, message=answer[:4000], random_id=0)
                except Exception:
                    log.exception("Command failed")
                    api.messages.send(peer_id=peer_id, message="⚠️ Ошибка команды. Подробности есть в логах Railway.", random_id=0)
        except Exception:
            log.exception("Long Poll disconnected; reconnect in 5 seconds")
            time.sleep(5)


if __name__ == "__main__":
    main()
