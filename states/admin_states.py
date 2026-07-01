"""
ProKinoBot — Admin panel uchun FSM holatlari (bosqichma-bosqich kino qo'shish).
"""
from aiogram.fsm.state import State, StatesGroup


class AddMovie(StatesGroup):
    waiting_poster = State()
    waiting_title = State()
    waiting_code = State()
    waiting_genre = State()
    waiting_year = State()
    waiting_description = State()
    waiting_video = State()  # birinchi qism (1-qism) videosi


class AddEpisode(StatesGroup):
    waiting_code = State()       # qaysi kinoga qism qo'shilayotgani (kod orqali)
    waiting_video = State()      # yangi qism videosi
    waiting_title = State()      # ixtiyoriy nom, masalan "2-qism" yoki "Finale"


class AddForceSubChannel(StatesGroup):
    waiting_chat_id = State()    # @username yoki -100... ID
    waiting_title = State()      # ko'rsatish uchun nom
    waiting_invite_link = State()  # "Obuna bo'lish" tugmasi uchun havola


class DeleteMovie(StatesGroup):
    waiting_code = State()       # o'chiriladigan kino kodi


class SearchMovie(StatesGroup):
    waiting_query = State()      # qidirilayotgan kino nomi


class EditMovie(StatesGroup):
    waiting_code = State()        # qaysi kino tahrirlanayotgani
    waiting_new_value = State()   # tanlangan maydon uchun yangi qiymat


class CloneMovie(StatesGroup):
    waiting_source_code = State()  # nusxa olinadigan kino kodi
    waiting_new_code = State()     # yangi kino kodi


class AdminMovieSearch(StatesGroup):
    waiting_query = State()       # admin uchun tezkor kino qidiruvi (kod yoki nom)


class UserSearch(StatesGroup):
    waiting_query = State()       # foydalanuvchi qidirish (ID/username/ism)


class GiveVip(StatesGroup):
    waiting_user_id = State()     # VIP beriladigan foydalanuvchi ID
    waiting_duration = State()    # necha kunga (yoki "muddatsiz")


class MassVip(StatesGroup):
    waiting_duration = State()    # ommaviy VIP muddati


class Broadcast(StatesGroup):
    waiting_text = State()        # yuborish uchun matn
    waiting_confirm = State()     # tasdiqlash


class AddTemplate(StatesGroup):
    waiting_name = State()
    waiting_text = State()


class ScheduleBroadcast(StatesGroup):
    waiting_text = State()
    waiting_datetime = State()    # "2026-07-01 18:00" formatida


class AddChannel(StatesGroup):
    """Eski AddForceSubChannel bilan bir xil — kanal qo'shish uchun ishlatiladi."""
    pass


class WelcomeMedia(StatesGroup):
    waiting_media = State()       # /start xabariga qo'shiladigan rasm/video


class WelcomeText(StatesGroup):
    waiting_text = State()        # /start matni


class ReportReply(StatesGroup):
    waiting_reply = State()       # shikoyatga javob yozish
