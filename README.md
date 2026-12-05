# MizouScreenShot — Exclusive Enigma2 Plugin by mizouh1984

بلوجن احترافي وحصري لـ **mizouh1984** مخصص لأجهزة **Enigma2** لالتقاط لقطات الشاشة بصيغة **PNG** عالية الجودة وتخزينها تلقائياً على القرص الصلب أو وحدة USB خارجية مع التسمية التلقائية بالتاريخ والوقت، متصفح صور مدمج، تخصيص الأزرار، والتحديث التلقائي المباشر عبر GitHub و E2 Store.

## المميزات الرئيسية | Features

- **جودة PNG أصلية (Lossless)**: يعتمد على `aio-grab` لتصوير الفيديو والـ OSD بدقة تصل إلى 4K UHD دون أي تأثير على بث القناة.
- **حفظ تلقائي بالتاريخ والوقت**: تسمية تلقائية للملفات مثل `Mizou_ChannelName_YYYY-MM-DD_HH-MM-SS.png` داخل مجلد مخصص (`/media/hdd/MizouScreenshots`).
- **دعم جميع وحدات التخزين**: القرص الصلب `/media/hdd`، الفلاش `/media/usb`، كارت الذاكرة `/media/sd`، أو أي مسار شبكة مع إمكانية استعراض الصور من متصفح ملفات الجهاز أو المعرض المدمج.
- **تخصيص زر الالتقاط**: تغيير زر الريموت والضغط القصير أو الطويل مباشرة من واجهة الإعدادات.
- **توافق شامل (IPK & DEB)**: متوافق مع Python 2.7 و Python 3.x على صور OpenATV, OpenPLi, OpenBH, OpenViX, Egami, Pure2, VTi و DreamOS (OE2.5 / OE2.6).
- **تحديث تلقائي مباشر**: يتحقق البلوجن من `version.json` على مستودع `mizouh1984/MizouScreenShot-Enigma2` ويثبت التحديث المناسب (`.ipk` أو `.deb`) تلقائياً.

## التثبيت عبر Telnet / SSH

### صور IPK (OpenATV, OpenPLi, OpenBH, OpenViX, VTi)
```sh
opkg install --force-overwrite https://github.com/mizouh1984/MizouScreenShot-Enigma2/releases/latest/download/enigma2-plugin-extensions-mizouscreenshot_1.0.1_all.ipk
```

### صور DreamOS DEB (OE2.5 / OE2.6)
```sh
dpkg -i https://github.com/mizouh1984/MizouScreenShot-Enigma2/releases/latest/download/enigma2-plugin-extensions-mizouscreenshot_1.0.1_all.deb
apt-get -f -y install
```

## النشر على GitHub و E2 Store
1. ارفع محتويات هذا المستودع إلى `https://github.com/mizouh1984/MizouScreenShot-Enigma2`.
2. أنشئ إصداراً (Release) بوسم `v1.0.1` أو شغّل GitHub Action لبناء ملفي `.ipk` و `.deb` تلقائياً.
3. استخدم ملفات `e2store.json` و `meta/plugin_mizouscreenshot.xml` و `version.json` لإضافة البلوجن إلى متجر **E2 Store**.
