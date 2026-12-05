# 📸 MizouScreenShot — Exclusive Enigma2 Plugin by mizouh1984

[![Release](https://img.shields.io/github/v/release/mizouh1984/MizouScreenShot-Enigma2?style=for-the-badge&color=007ec6&label=Release)](https://github.com/mizouh1984/MizouScreenShot-Enigma2/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/mizouh1984/MizouScreenShot-Enigma2/total?style=for-the-badge&color=2ea44f&label=Downloads)](https://github.com/mizouh1984/MizouScreenShot-Enigma2/releases)
[![Enigma2](https://img.shields.io/badge/Enigma2-Py2%20%7C%20Py3%20%7C%20DreamOS-orange?style=for-the-badge)](https://github.com/mizouh1984/MizouScreenShot-Enigma2)

بلوجن احترافي وحصري من تطوير **mizouh1984** لأجهزة **Enigma2** لالتقاط لقطات الشاشة بصيغة **PNG** أصلية عالية الجودة (حتى دقة 4K UHD)، مع الحفظ التلقائي بالتاريخ والوقت، معرض صور مدمج، تخصيص كامل لأزرار الريموت، والتحديث التلقائي المباشر عبر GitHub و **E2 Store**.

---

## ✨ المميزات الرئيسية | Key Features

- **جودة PNG أصلية (Lossless):** يعتمد على محرك `aio-grab` لتصوير البث المباشر وواجهة القوائم (OSD) بدقة تصل إلى **4K UHD** دون أي تأثير أو تقطيع على القناة.
- **تسمية وحفظ تلقائي:** تنظيم وحفظ اللقطات تلقائياً بصيغة `Mizou_ChannelName_YYYY-MM-DD_HH-MM-SS.png` داخل مجلد `/media/hdd/MizouScreenshots`.
- **دعم شامل لوحدات التخزين:** يدعم القرص الصلب (`/media/hdd`)، وحدات الفلاش (`/media/usb`)، كروت الذاكرة (`/media/sd`)، أو مسارات الشبكة، مع متصفح ومعرض صور مدمج لاستعراض اللقطات وحذفها مباشرة من الرسيفر.
- **تخصيص زر الالتقاط:** إمكانية اختيار زر الريموت المناسب وتحديد نوع الضغط (ضغطة قصيرة أو طويلة) مباشرة من إعدادات البلوجن.
- **توافق واسع (IPK & DEB):** يعمل بسلاسة على بيئتي **Python 2.7** و **Python 3.x** وعلى مختلف الصور:
  - `OpenATV` • `OpenPLi` • `EGAMI` • `OpenBH` • `OpenViX` • `Pure2` • `VTi` • `TeamBlue`
  - صور `DreamOS` (`OE2.5` / `OE2.6`)
- **تحديث تلقائي مدمج (OTA):** يفحص البلوجن ملف `version.json` في المستودع ويقوم بتحميل وتثبيت التحديث المناسب (`.ipk` أو `.deb`) بضغطة زر.

---

## 🚀 التثبيت عبر Telnet / SSH

### 1️⃣ أجهزة IPK (OpenATV, OpenPLi, EGAMI, OpenBH, OpenViX, VTi)
انسخ الأمر التالي والصقه في نافذة Telnet أو SSH واضغط `Enter`:

```sh
wget -qO /tmp/mizouscreenshot.ipk [https://github.com/mizouh1984/MizouScreenShot-Enigma2/releases/latest/download/enigma2-plugin-extensions-mizouscreenshot_1.0.1_all.ipk](https://github.com/mizouh1984/MizouScreenShot-Enigma2/releases/latest/download/enigma2-plugin-extensions-mizouscreenshot_1.0.1_all.ipk) && opkg install --force-overwrite /tmp/mizouscreenshot.ipk && rm -f /tmp/mizouscreenshot.ipk
