# rssi_node_finder

Код и результаты к статье «Сравнение RSSI и FTM/RTT для Wi-Fi-позиционирования в помещениях: анализ двух открытых наборов данных (ESP32-C3 и смартфон)» (Оналбеков Н.Д., науч. рук. Юсупова Г.М., ALT Университет, 2026).

## Данные (не входят в репозиторий)
- ESP32C3 WiFi FTM RSSI Indoor Localization — Yuen et al., Zenodo, DOI [10.5281/zenodo.10883013](https://doi.org/10.5281/zenodo.10883013), CC BY 4.0
- WiFi RSS & RTT dataset with different LOS conditions — Feng, Nguyen, Luo, Zenodo, DOI [10.5281/zenodo.11558792](https://doi.org/10.5281/zenodo.11558792), CC BY 4.0

Распакуйте архивы так:
```
DATA/ftm/ESP32C3_WiFi_FTM_RSSI/...
DATA/rh/WiFi_RSS_RTT_Dataset_for_Model_Selection-master/...
```

## Запуск
```
pip install -r requirements.txt
python3 analysis_v2.py DATA OUT      # все расчёты, OUT/results_v2.json (~30 мин)
python3 figs_v2.py OUT                # рисунки 1–2
```
`results/results_v2.json` и `figures/` — результаты, использованные в статье.

## Что считается
Метод радиокарт (kNN, random forest) по RSSI, FTM/RTT и их взвешенному объединению; контроль (средняя позиция, сильнейшая AP); бутстреп по опорным точкам с поправкой Холма; чувствительность (усреднение сканов, константы пропусков, 5 AP из 8, день 1 → день 2); мультилатерация с подгонкой положений AP по калибровочным точкам и зависимость ошибки от числа калибровочных точек.

Допущения: координаты набора Royal Holloway умножены на шаг сетки 0,6 м; единица поля FTM набора ESP32-C3 считается неизвестной, дальность получается линейной калибровкой.
