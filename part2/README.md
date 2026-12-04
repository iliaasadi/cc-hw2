# صف نوبت آزمایشگاه

از پوشهٔ `part2` با Python 3.12 روی Linux:

```sh
python -m pip install -r requirements-dev.txt
pytest
```

برای اجرای محلی و آزمایش سه replica:

```sh
cp .env.example .env
docker compose -p cc-hw2 up -d --build --scale app=3
docker compose -p cc-hw2 ps
docker compose -p cc-hw2 logs proxy
```

اگر پورت 8000 آزاد نیست، `APP_PORT` را در `.env` تغییر دهید. در Postman فقط `baseUrl` را مطابق همین پورت تنظیم کنید. تنها nginx پورت میزبان دارد. بعد از تغییر تعداد یا جایگزینی replicaها با `docker compose -p cc-hw2 restart proxy` آدرس‌ها را دوباره بخوانید.

- `GET /health` متن `ok` می‌دهد.
- `POST /join` با `{"name":"Ali"}` طول جدید صف را می‌دهد.
- `POST /next` اولین نام را برمی‌گرداند. صف خالی `404 empty` می‌دهد.

از صف خالی استفاده کنید. دستور `--drain` پس از ۲۰۰ درخواست join، محتوای همین صف را مصرف می‌کند.

```sh
python tools/concurrent_join.py --url http://127.0.0.1:8000 --drain
python tools/concurrent_next.py --url http://127.0.0.1:8000
docker compose -p cc-hw2 down
```

`down` عادی volume را نگه می‌دارد. برای آزمایش مجدد می‌توان یک پروژهٔ Compose با نام و پورت متفاوت ساخت تا صف تازه باشد. برای مقایسه، نسخهٔ بدون قفل در commit `7950413` و حالت تک‌نسخه در tag `demo-single-app` از تاریخچهٔ مخزن قابل بازیابی‌اند.

## اجرای اختیاری Redis و Prometheus

این اجرا یک پروژهٔ Compose جدا دارد. `REDIS_URL` و `REDIS_ADDR` از محیط گرفته می‌شوند. Redis و exporter فقط روی شبکۀ داخلی در دسترس‌اند.

```sh
APP_PORT=18012 docker compose -p hw2-bonus -f compose.yaml -f compose.bonus.yaml up -d --build --scale app=3
APP_PORT=18012 docker compose -p hw2-bonus -f compose.yaml -f compose.bonus.yaml restart proxy
python tools/concurrent_join.py --url http://127.0.0.1:18012 --drain
python tools/concurrent_next.py --url http://127.0.0.1:18012
```

Prometheus در `http://127.0.0.1:9090` است. برای بازسازی Redis، ابتدا فقط `db` را با `rm -sf db` حذف و با `up -d db` برگردانید. همان فایل‌های Compose و نام پروژه را به کار ببرید و volume را حفظ کنید. Redis با AOF و همگام‌سازی یک‌ثانیه‌ای کار می‌کند.

## صفحهٔ استاتیک و بازگشت نسخه

[صفحهٔ تمرین روی GitHub Pages](https://iliaasadi.github.io/cc-hw2/) تگ و متن همان نسخه را نشان می‌دهد. گردش‌کار `ci.yml` پس از push موفق شاخهٔ اصلی صفحه را منتشر می‌کند. برای بازگرداندن نسخهٔ قبلی، در تب Actions گردش‌کار `Deploy a Pages tag` را باز کنید و تگ دلخواه را در ورودی `tag` بدهید.
