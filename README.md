<div dir="rtl">

# Angry Birds 2 בעברית 🐦

מוד מעריצים לא רשמי ל-Angry Birds 2 (אנדרואיד, גרסה 26.8.1): המשחק בעברית, ובמקום החזירים יש קריקטורות של פוליטיקאים ישראלים. הציפורים נשארו כמו שהן.

![שלב](screenshots/level.jpg)

## מה יש כאן

- **תרגום לעברית:** כל 5,617 הטקסטים במשחק.
- **כתיבה מימין לשמאל:** כולל מספרים, סימני פיסוק ומילים באנגלית באמצע משפט.
- **אותיות עבריות:** נוספו לגופנים של המשחק, על בסיס הגופן החופשי Rubik.
- **דמויות במקום החזירים:** ציורים מקוריים שזזים, ממצמצים ומדברים עם האנימציות של המשחק.

| במקום | הדמות |
|---|---|
| מלך החזירים | ביבי נתניהו |
| מנהל העבודה | אביגדור ליברמן |
| השף | בצלאל סמוטריץ' |
| חזיר גדול | בני גנץ |
| חזיר בינוני | איתמר בן גביר |
| חזיר קטן | יאיר לפיד |

![הדמויות](art/preview.png)

![מקרוב](screenshots/closeup.jpg)
![שלב 2](screenshots/level2.jpg)
![מפתח ציפור](screenshots/key.jpg)

## חשוב לדעת

- **אין כאן קובץ משחק להורדה.** המאגר כולל רק כלים, תרגום וציורים מקוריים, בלי קבצים של Rovio. צריך עותק משלכם של המשחק.
- גרסה ששונתה חתומה במפתח אחר, ולכן אי אפשר להתקין אותה מעל המשחק מ-Google Play.
- שימוש בגרסה ששונתה עלול להפר את תנאי השימוש של Rovio ולהוביל לחסימת החשבון. כדאי לשחק כאורח.
- הדמויות הן סאטירה מצוירת, מכל צדי המפה הפוליטית.

## איך בונים

צריך Python 3.10 ומעלה, Go, ו-Android build-tools לחתימה.

</div>

```
pip install UnityPy fonttools pillow numpy
python tools/build.py <folder with the split APKs> work
python tools/universal.py work/out/base.apk work/out/split_config.arm64_v8a.apk work/out/split_UnityDataAssetPack.apk ab2-he.apk
zipalign -p 4 ab2-he.apk ab2-he-aligned.apk
apksigner sign --ks <your keystore> ab2-he-aligned.apk
```

<div dir="rtl">

הבנייה מתאימה רק לגרסה 26.8.1 ולמכשירי arm64.

כדי לשנות דמות, עורכים את `tools/art.py`, מריצים `python tools/art.py` (דורש Playwright ו-Chrome) ובונים שוב. את התרגום עורכים ב-`translations/`.

## רישיון

הקוד, התרגום והציורים ברישיון MIT. הגופן Rubik ברישיון OFL. ‏Angry Birds הוא סימן מסחרי של Rovio, והפרויקט אינו קשור לחברה ואינו מאושר על ידה.

</div>
