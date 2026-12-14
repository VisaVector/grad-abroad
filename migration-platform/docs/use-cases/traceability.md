# ماتریس ردیابی Use Case به اپ و تسک

## نگاشت کلی اپ به تسک
| اپ | تسک‌ها | فاز |
|---|---|---|
| common | ۲ | ۰ |
| catalog | ۴، ۵ | ۱ (MVP) |
| guides | ۶ تا ۱۰ | ۱ (MVP) |
| accounts | ۱۳، ۱۴ | ۲ |
| notifications (در common یا اپ جدا) | ۱۵ | ۲ |
| institutions | ۱۶ | ۳ |
| blog | ۱۷ | ۳ |
| consulting | ۱۸، ۱۹ | ۴ |
| documents | ۲۰ | ۴ |
| payments | ۲۱ | ۵ |
| AI adapter (consulting/adapters) | ۲۲ | ۵ |

## جدول use caseها (در جلسه پر شود)
| UC | عنوان | منبع (A/B/هر دو) | زیرسیستم | اپ | تسک | اولویت | Issue |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

## ساخت issue ها به‌صورت گروهی (اختیاری)
```bash
gh issue create --title "UC-XX: عنوان" --label backend --body "اپ: guides | تسک: 10"
```
