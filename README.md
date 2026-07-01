# ProKinoBot

Telegram orqali kino izlash va tomosha qilish boti. **To'liq professional admin panel** (26 ta bo'lim, hammasi tugmali) + foydalanuvchi menyusi.

## Admin panel — `/admin`

Barcha bo'limlar to'liq ishlaydi:

| Bo'lim | Tavsif |
|---|---|
| 🎬 Kino qo'shish | Bosqichma-bosqich: poster → nom → kod → janr → yil → tavsif → video |
| ✏️ Tahrirlash | Nom, tavsif, yil, poster, janr — istalganini o'zgartirish, nashr/VIP holatini almashtirish |
| 🗑 O'chirish | Kod orqali tezkor o'chirish (tasdiqlash bilan) |
| 🔎 Kino topish | Kod yoki nom bo'yicha qidirib, tafsilotini ko'rish |
| 📋 Buyurtmalar | Foydalanuvchilar so'ragan (botda topilmagan) kinolar ro'yxati |
| 💬 Izohlar | Barcha izohlarni ko'rish, yashirish/o'chirish (moderatsiya) |
| 👥 Foydalanuvchilar | To'liq ro'yxat, har birini bloklash/blokdan chiqarish |
| 🔍 User qidirish | ID, username yoki ism bo'yicha qidirish |
| 💎 VIP berish | Bitta foydalanuvchiga muddat bilan (7/30/90 kun yoki muddatsiz) |
| 🎁 Ommaviy VIP | Barcha foydalanuvchilarga bir vaqtda VIP berish |
| 🟢 Faol userlar | 24 soat / 7 kun / 30 kunlik faollik statistikasi |
| 💰 Daromad hisobot | VIP statistikasi (to'lov tizimi ulanmagani uchun hozircha shunga asoslangan) |
| 📺 Qism qo'shish | Mavjud kinoga yangi qism biriktirish (avtomatik raqamlanadi) |
| 🧬 Kino klonlash | Mavjud kinodan andoza sifatida nusxa yaratish (yangi kod bilan) |
| 📈 Kino analitik | Har bir kino uchun: ko'rishlar, sevimlilar, izohlar, tomosha voqealari |
| 📤 Export | Barcha kinolarni JSON fayl sifatida yuklab olish |
| 📣 Broadcast | Barcha foydalanuvchilarga darhol ommaviy xabar yuborish |
| 📝 Xabar shablonlari | Tez-tez ishlatiladigan xabarlarni saqlab qo'yish, bir bosishda yuborish |
| 📢 Kanallar | Majburiy obuna kanallarini qo'shish/o'chirish |
| 📊 Kanal statistika | Har bir majburiy kanalning a'zolar soni |
| 📊 Statistika | Umumiy: foydalanuvchilar, kinolar, qismlar, ko'rishlar, eng mashhur kino |
| ⏰ Rejalashtirilgan | Kelajakdagi sanaga xabar rejalashtirish (avtomatik yuboriladi) |
| ⚠️ Shikoyatlar | Foydalanuvchi shikoyatlari (`/report` orqali yuborilgan) |
| 🖼 Welcome Media | `/start` xabariga rasm/video biriktirish |
| 💬 Welcome Matn | `/start` matnini o'zgartirish |
| ⚙️ Sozlamalar | Barcha sozlamalarning umumiy ko'rinishi |
| 🔧 Texnik uzilish | Botni vaqtincha o'chirish (adminlar bundan ozod) |

Eski komandalar (`/addmovie`, `/addepisode`, `/cancel`) ham hali ishlaydi.

## Foydalanuvchi menyusi

Barcha tugmalar to'liq ishlaydi: 🎬 Katalog, 🔍 Qidiruv, 🆕 Yangi kinolar, 🎲 Tasodifiy, ❤️ Saqlangan, 🕘 Keyinroq ko'rish, 🎭 Janr bo'yicha, 📅 Yil bo'yicha, 🏆 TOP kinolar, 🔥 Trending, 👤 Profil.

Qo'shimcha: kino kodi topilmasa "📩 Buyurtma berish" tugmasi chiqadi (admin panelidagi Buyurtmalar bo'limiga tushadi). `/report <matn>` orqali shikoyat yuborish mumkin.

**Ko'p qismli kinolar**: kinoning bir nechta qismi bo'lsa, ro'yxat chiqadi.

**Avtomatik kanal posti**: kino/qism qo'shilganda `POST_CHANNEL`ga post yuboriladi (poster + ma'lumot + "Tomosha qilish" tugmasi — deep link orqali kino kodi avtomatik ochiladi).

**Majburiy obuna**: har bir amalda tekshiriladi (adminlar ozod).

## O'rnatish

```bash
cd prokinobot
pip install -r requirements.txt
cp .env.example .env
```

`.env`: `BOT_TOKEN`, `ADMIN_IDS`, `POST_CHANNEL`, `BOT_USERNAME` to'ldiring.

## Ishga tushirish

```bash
python bot.py
```

## Sinab ko'rish

1. `/admin` — barcha 26 ta tugmani birma-bir bosib ko'ring, har biri javob qaytarishi kerak
2. 🎬 Kino qo'shish → to'liq kino qo'shing
3. ✏️ Tahrirlash → shu kino kodini kiriting → nomini o'zgartirib ko'ring
4. 🧬 Kino klonlash → shu kinodan nusxa yarating
5. 📈 Kino analitik → statistikasini ko'ring
6. 👥 Foydalanuvchilar → o'zingizni ro'yxatda ko'ring (avval botga `/start` bosgan bo'lishingiz kerak boshqa hisobdan)
7. 💎 VIP berish → biror foydalanuvchiga VIP bering
8. 📣 Broadcast → sinov xabari yuboring
9. 📢 Kanallar → majburiy obuna kanali qo'shing
10. 🔧 Texnik uzilish → yoqib ko'ring, boshqa hisobdan botga yozing (ishlamasligi kerak), keyin o'chiring

## Loyiha tuzilishi

```
prokinobot/
├── bot.py                          # Ishga tushirish + rejalashtirilgan xabar worker
├── config.py
├── database/
│   ├── models.py                    # 14 ta jadval (Movie, Episode, User, Comment, MovieRequest, Report...)
│   ├── engine.py
│   └── crud.py                       # Barcha so'rovlar (600+ qator)
├── handlers/
│   ├── user/
│   │   ├── start.py                  # /start (+ deep link, welcome media/matn), profil
│   │   ├── catalog.py                # Kod qidiruv, katalog, tomosha qilish
│   │   ├── lists.py                   # Yangi/TOP/Trending/Sevimlilar/Keyinroq ko'rish
│   │   ├── filters.py                 # Janr/Yil bo'yicha
│   │   ├── search.py                  # Nom bo'yicha qidiruv
│   │   └── requests.py                # Buyurtma berish, /report
│   └── admin/
│       ├── panel.py                   # Bosh menyu, kanallar, kinolar ro'yxati, statistika
│       ├── content.py                 # Kino/Qism qo'shish
│       ├── edit.py                     # Tahrirlash, klonlash, topish, analitika
│       ├── users.py                    # Foydalanuvchilar, VIP, faol userlar, daromad
│       ├── moderation.py               # Buyurtmalar, Izohlar, Shikoyatlar
│       ├── broadcast.py                # Broadcast, shablonlar, rejalashtirilgan
│       └── settings_ext.py             # Kanal statistika, Export, Welcome, Sozlamalar, Texnik uzilish
├── keyboards/
│   ├── user_main.py
│   ├── movie.py
│   └── admin_panel.py                 # Barcha admin tugmalari (300+ qator)
├── middlewares/
│   ├── force_sub.py                   # Majburiy obuna tekshiruvi
│   └── maintenance.py                  # Texnik uzilish tekshiruvi
├── states/
│   └── admin_states.py                # Barcha FSM holatlar
├── utils/
│   ├── movie_display.py
│   ├── channel_post.py
│   ├── force_sub.py
│   └── filters.py
└── requirements.txt
```
