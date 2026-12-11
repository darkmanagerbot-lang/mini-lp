import re, time, os
from mini_lp.runtime import set_api
from mini_lp.services.math_solver import solve
from mini_lp.services.weather import get_weather
from mini_lp.services.images import make_text_card

HELP = """[👾] LP bot — 7 разделов

🚀 1. Авто-функции
авто, +набор, -набор, -наборы, +ферма, -ферма, +реакция, -реакция,
+выход, -выход, +обложка, -обложка, обложка обновить, время,
+пост, -пост, посты, стоп, +таймер, -таймер, таймеры, стоптаймеры,
+триггер, -триггер, триггеры

👤 2. Информационные
пинг, хелп, чек, рег, группы, смс, ии, -ии, погода, перевод, реши, онлайн

📑 3. Изображения
цит, сертф, жмых, тян, ножки, цитфон, дем

🚬 4. Взаимодействия
дд, редач, +др, -др, +чс, -чс, +инвайт, -инвайт, +ком, -ком,
+игнор, -игнор, игноры, кик, добавить, влс, прочитать, закреп,
откреп, +админ, -админ

🎧 5. Аудио
аудио, +гс, -гс, гсы, вгс, скажи

⚙️ 6. Настройки
префикс, +преф, -преф, префдов

📌 7. Остальное
+рп, -рп, рпс, рп, анимки, анимка, +анимка, -анимка,
-анимвремя, +дов, -дов, довы, +кружок, -кружок, кружки,
+стик, -стик, стики, стик, +шаб, -шаб, шаб, шабы

Примечание: часть команд требует ответа на сообщение, прав администратора VK или отдельного API-сервиса.
"""

def get_id(arg):
    m=re.search(r"(?:id|vk\.com/)(\d+)",arg or "")
    if m: return int(m.group(1))
    return int(arg) if (arg or "").isdigit() else None

def dispatch(raw, peer, api, db, event):
    set_api(api)
    p=raw.split(maxsplit=1); cmd=p[0].lower(); arg=p[1].strip() if len(p)>1 else ""

    if cmd in ("хелп","help","помощь"): return HELP
    if cmd in ("пинг","ping"): return "🏓 Mini LP работает."
    if cmd=="префикс":
        if not arg or len(arg)>5 or " " in arg: return "Использование: префикс [1–5 символов]"
        db.set_prefix(peer,arg); return f"✅ Префикс изменён: {arg}"
    if cmd=="префдов":
        if not arg: return "Использование: префдов [символы]. Отдельный префикс доверенных пока не поддержан."
        return "Функция отдельного префикса доверенных запланирована."
    if cmd in ("+дов","-дов","+игнор","-игнор"):
        uid=get_id(arg)
        if not uid: return f"Укажи ID: {cmd} [id]"
        table="trusted" if "дов" in cmd else "ignored"
        if cmd.startswith("+"): db.add_id(table,peer,uid); return f"✅ {uid} добавлен."
        db.remove_id(table,peer,uid); return f"✅ {uid} удалён."
    if cmd in ("довы","игноры"):
        ids=db.list_ids("trusted" if cmd=="довы" else "ignored",peer)
        return "\n".join(map(str,ids)) if ids else "Список пуст."
    if cmd=="+шаб":
        if " " not in arg: return "Использование: +шаб [название] [текст]"
        name,body=arg.split(" ",1); db.save_item(peer,"template",name,body); return f"✅ Шаблон «{name}» сохранён."
    if cmd=="-шаб":
        return "Удалено." if db.delete_item(peer,"template",arg) else "Шаблон не найден."
    if cmd=="шабы":
        names=db.list_items(peer,"template"); return "\n".join(names) if names else "Шаблонов нет."
    if cmd=="шаб":
        return db.get_item(peer,"template",arg) or "Шаблон не найден."
    if cmd=="+рп":
        if "-" not in arg: return "Использование: +рп [название]-[текст действия]"
        name,body=arg.split("-",1); db.save_item(peer,"rp",name.strip(),body.strip()); return "✅ RP сохранён."
    if cmd=="-рп": return "Удалено." if db.delete_item(peer,"rp",arg) else "RP не найден."
    if cmd=="рпс":
        x=db.list_items(peer,"rp"); return "\n".join(x) if x else "RP нет."
    if cmd=="рп":
        if not arg: return "Использование: рп [название]"
        return db.get_item(peer,"rp",arg) or "RP не найден."
    if cmd=="+анимка":
        if " " not in arg: return "Использование: +анимка [название] [кадры через #$]"
        n,b=arg.split(" ",1); db.save_item(peer,"animation",n,b); return "✅ Анимация сохранена как текстовый сценарий."
    if cmd=="анимки":
        x=db.list_items(peer,"animation"); return "\n".join(x) if x else "Анимаций нет."
    if cmd=="анимка":
        return db.get_item(peer,"animation",arg) or "Анимация не найдена."
    if cmd=="-анимка": return "Удалено." if db.delete_item(peer,"animation",arg) else "Анимация не найдена."
    if cmd=="+кружок":
        return "Сохранение видеокружков требует обработки вложения VK; модуль вложений нужно настроить отдельно."
    if cmd in ("кружки","стики","гсы","посты","триггеры","таймеры"):
        kind={"кружки":"circle","стики":"sticker","гсы":"voice","посты":"repost","триггеры":"trigger"}.get(cmd)
        if kind:
            x=db.list_items(peer,kind); return "\n".join(x) if x else "Список пуст."
        return "Таймеры создаются командой +таймер [секунды] [текст]."
    if cmd=="+таймер":
        if " " not in arg: return "Использование: +таймер [секунды] [текст]"
        a,b=arg.split(" ",1)
        try: seconds=int(a)
        except ValueError: return "Время укажи в секундах."
        if seconds<5 or seconds>86400: return "Разрешённый интервал: 5 секунд — 24 часа."
        db.add_timer(peer,b,time.time()+seconds,0); return f"⏰ Таймер создан на {seconds} сек."
    if cmd=="стоптаймеры": return f"Остановлено таймеров: {db.stop_timers(peer)}"
    if cmd=="-таймер":
        try: tid=int(arg)
        except ValueError: return "Укажи номер таймера."
        return "Таймер остановлен." if db.delete_timer(peer,tid) else "Таймер не найден."
    if cmd=="погода":
        if not arg: return "Использование: погода [город]"
        try: return get_weather(arg)
        except Exception: return "Не удалось получить погоду. Попробуй позже."
    if cmd=="реши":
        try: return f"🧮 Ответ: {solve(arg)}"
        except Exception: return "Не удалось разобрать пример. Поддерживаются числа и + - * / ** % со скобками."
    if cmd=="чек":
        uid=get_id(arg) or getattr(event,"user_id",0)
        try:
            u=api.users.get(user_ids=uid,fields="online,screen_name")[0]
            status="онлайн" if u.get("online") else "не в сети"
            return f"👤 {u.get('first_name','')} {u.get('last_name','')}\nID: {uid}\nСтатус: {status}\nhttps://vk.com/id{uid}"
        except Exception: return "Не удалось получить профиль. Проверь ID или доступность профиля."
    if cmd=="цит":
        if not arg: return "Ответь на сообщение командой цит [текст]. Генерация карточки будет доступна в следующем обновлении."
        return "Для генерации цитаты в этой сборке нужен текст после команды: цит [текст]."
    if cmd=="дем":
        if not arg: return "Использование: дем [верхний текст] / [нижний текст]"
        try:
            top,bottom=(arg.split("/",1)+[""])[:2]
            path=make_text_card(top.strip(),"/tmp/mini_lp_demotivator.jpg",bottom.strip())
            return "🖼 Макет создан локально: "+path+" (загрузка изображения в VK ещё не подключена)."
        except Exception: return "Не удалось создать изображение."
    if cmd=="авто": return "Авто-функции: таймеры и триггеры доступны. Остальные переключатели пока не активированы."
    if cmd in ("+триггер","-триггер","триггеры"):
        if cmd=="триггеры":
            rows=db.list_triggers(peer)
            return "\n".join(f"{r[0]}. [{r[1]}] {r[2]} → {r[3]}" for r in rows) if rows else "Триггеров нет."
        if cmd=="-триггер":
            try: return "Триггер удалён." if db.delete_trigger(peer,int(arg)) else "Не найден."
            except ValueError: return "Укажи номер триггера."
        parts=arg.split(maxsplit=2)
        if len(parts)<3: return "Использование: +триггер [all/упом] [слово] [ответ]"
        mode,needle,answer=parts
        if mode not in ("all","упом"): return "Режим: all или упом."
        db.add_trigger(peer,mode,needle,answer); return "✅ Триггер сохранён."
    if cmd=="-ии": return "История ИИ очищена (постоянная история ИИ в этой версии не хранится)."
    if cmd=="ии": return "ИИ требует отдельный API-ключ. Добавь AI_API_KEY и выбери провайдера в следующей настройке."
    if cmd=="перевод": return "Переводчик требует подключённого сервиса перевода; в этой сборке не отправляет текст третьим сторонам."
    if cmd=="онлайн": return "VK может не предоставлять полный достоверный список онлайн-участников беседы."
    if cmd in ("рег","группы"): return "VK не гарантирует доступ к дате регистрации и полному списку групп пользователя через стандартный API."
    if cmd in ("дд","редач","закреп","откреп","кик","добавить","+админ","-админ"):
        return "Эта операция доступна только при наличии соответствующих прав VK и будет подключаться отдельно. Автоматическое массовое управление участниками отключено."
    if cmd in ("прочитать","влс","+инвайт","+ком","+пост","+гс","вгс","скажи","аудио"):
        return "Функция требует отдельного разрешённого API/медиа-модуля. Массовые приглашения, сбор участников и нежелательные сообщения не выполняются."
    if cmd in ("тян","ножки"): return "Эта команда с контентом пока не подключена."
    return "Команда распознана в общем списке, но обработчик ещё не подключён. Напиши .хелп."
