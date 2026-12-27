# MizouScreenShot — Exclusive Enigma2 PNG & 4K Video Studio by mizouh1984

بلوجن احترافي وحصري لـ **mizouh1984** مخصص لأجهزة **Enigma2** لالتقاط لقطات الشاشة بصيغة **PNG** عالية الجودة وتسجيل فيديو **4K UHD حقيقي** بصيغة **MPEG-TS** الأصلية دون أي إعادة ترميز، مع تخصيص كامل للأزرار، مؤشر تسجيل صغير قابل للإخفاء، معارض داخلية للمعاينة والحذف وإعادة التسمية، وفحص المساحة والحد الأقصى لمدة التسجيل على USB أو HDD.

## المميزات الرئيسية | Features

- **تسجيل فيديو 4K حقيقي (Lossless Native TS)**: تسجيل مباشر من التيونر بدقة البث الأصلية حتى 4K UHD HEVC مع إمكانية تعيين زر اختصار مستقل لبدء وإيقاف التسجيل.
- **مؤشر تسجيل صغير قابل للإخفاء**: شريط علوي شفاف وخفيف يعرض حالة `REC 4K` والعداد الزمني مع إمكانية إخفائه وإظهاره أثناء التسجيل.
- **فحص المساحة وحد أقصى للمدة**: يتحقق البلوجن من المساحة الفارغة قبل وأثناء التسجيل (الحد الأدنى `500 MB`) ويوقف التسجيل تلقائياً عند بلوغ المدة القصوى (`60 min`).
- **معارض داخلية للصور والفيديو**: تصفح ومعاينة وتشغيل (`MoviePlayer`) وحذف وإعادة تسمية الملفات بأسماء تلقائية من اسم القناة والتاريخ والوقت داخل مجلدات مخصصة.
- **جودة PNG أصلية (Lossless)**: يعتمد على `aio-grab` لتصوير الفيديو والـ OSD بدقة تصل إلى 4K UHD دون أي تأثير على بث القناة.
- **تخصيص الأزرار**: تغيير زر تصوير الشاشة وزر تسجيل الفيديو (ضغط قصير أو مطوّل) مباشرة من واجهة الإعدادات.
- **توافق شامل (IPK & DEB)**: متوافق مع Python 2.7 و Python 3.x على صور OpenATV, OpenPLi, OpenBH, OpenViX, Egami, Pure2, VTi و DreamOS (OE2.5 / OE2.6).
- **تحديث تلقائي مباشر**: يتحقق البلوجن من `version.json` على مستودع `mizouh1984/MizouScreenShot-Enigma2` ويثبت التحديث المناسب (`.ipk` أو `.deb`) تلقائياً.

## التثبيت عبر Telnet / SSH

### صور IPK (OpenATV, OpenPLi, OpenBH, OpenViX, VTi)
```sh
opkg install --force-overwrite https://github.com/mizouh1984/MizouScreenShot-Enigma2/releases/latest/download/enigma2-plugin-extensions-mizouscreenshot_1.1.0_all.ipk
```

### صور DreamOS DEB (OE2.5 / OE2.6)
```sh
dpkg -i https://github.com/mizouh1984/MizouScreenShot-Enigma2/releases/latest/download/enigma2-plugin-extensions-mizouscreenshot_1.1.0_all.deb
apt-get -f -y install
```

## النشر على GitHub و E2 Store
1. ارفع محتويات هذا المستودع إلى `https://github.com/mizouh1984/MizouScreenShot-Enigma2`.
2. أنشئ إصداراً (Release) بوسم `v1.1.0` أو شغّل GitHub Action لبناء ملفي `.ipk` و `.deb` تلقائياً.
3. استخدم ملفات `e2store.json` و `meta/plugin_mizouscreenshot.xml` و `version.json` لإضافة البلوجن إلى متجر **E2 Store**.
