import json, sys, docx
from docx.shared import Pt, Cm, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
TPL, RES, FIGDIR, OUT = sys.argv[1:5]
R = json.load(open(RES)); F=R['fp']; M=R['ml']
d = docx.Document(TPL); body=d.element.body
for el in list(body):
    if not el.tag.endswith('sectPr'): body.remove(el)
STY='No Spacing'
def c(x,n=2): return f"{x:.{n}f}".replace('.', ',')
def para(text='', align=A.JUSTIFY, indent=True, bold=False, italic=False, size=12, runs=None, keep=False):
    p=d.add_paragraph(style=STY); p.alignment=align
    if indent: p.paragraph_format.first_line_indent=Emu(360045)
    for t,b,i in (runs or [(text,bold,italic)]):
        rr=p.add_run(t); rr.bold=b; rr.italic=i; rr.font.size=Pt(size); rr.font.name='Times New Roman'; rr._element.rPr.rFonts.set(qn('w:eastAsia'),'Times New Roman')
    if keep: p.paragraph_format.keep_with_next=True
    return p
def head(t): para(t,align=A.CENTER,indent=False,bold=True,keep=True)
def blank(): para('',indent=False)
def table(hdr, rows, widths, size=9.5):
    t=d.add_table(rows=1+len(rows), cols=len(hdr)); t.style='Table Grid'; t.autofit=False
    for gc,wd in zip(t._tbl.tblGrid.findall(qn('w:gridCol')),widths): gc.set(qn('w:w'),str(int(wd*567)))
    for row in t.rows:
        trPr=row._tr.get_or_add_trPr(); trPr.append(OxmlElement('w:cantSplit'))
    for i,row in enumerate([hdr]+rows):
        for j,val in enumerate(row):
            cl=t.cell(i,j); cl.width=Cm(widths[j]); p=cl.paragraphs[0]; p.style=d.styles[STY]
            p.alignment=A.CENTER if j else A.LEFT; p.paragraph_format.keep_with_next=(i<len(rows))
            rr=p.add_run(val); rr.font.size=Pt(size); rr.bold=(i==0); rr.font.name='Times New Roman'
ESP=['esp32:ECS1stFloor','esp32:EOW3rdFloorDay2','esp32:EOW5thFloor']; RH=['rh:lecture_theatre','rh:corridor','rh:office']; ORDER=ESP+RH
NAMES={'esp32:ECS1stFloor':'ECS-1','esp32:EOW3rdFloorDay2':'EOW-3','esp32:EOW5thFloor':'EOW-5','rh:lecture_theatre':'аудитория','rh:corridor':'коридор','rh:office':'офис'}
mn=lambda ks,m: min(F[k][m]['mean'] for k in ks); mx=lambda ks,m: max(F[k][m]['mean'] for k in ks)
D=lambda k,p: F[k][p]
def pv(p): return 'p < 0,001' if p<0.001 else f"p = {c(p,3)}"
bestfp=lambda k: min(F[k]['rss']['mean'],F[k]['ftm']['mean'])

# ---------- title ----------
para('СРАВНЕНИЕ RSSI И FTM/RTT ДЛЯ WI-FI-ПОЗИЦИОНИРОВАНИЯ В ПОМЕЩЕНИЯХ: АНАЛИЗ ДВУХ ОТКРЫТЫХ НАБОРОВ ДАННЫХ (ESP32-C3 И СМАРТФОН)', align=A.CENTER, indent=False, bold=True)
blank()
para('Оналбеков Нурбол Дулатулы, магистрант', align=A.RIGHT, indent=False, bold=True, italic=True)
para('Научный руководитель: PhD, ассоциированный профессор Юсупова Г.М.', align=A.RIGHT, indent=False, italic=True)
para('АО «ALT Университет имени Мухамеджана Тынышпаева», г. Алматы, Казахстан', align=A.RIGHT, indent=False, italic=True)
blank()
head('АННОТАЦИЯ')
para("В статье на двух открытых наборах реальных измерений сравниваются два признака Wi-Fi для определения положения внутри помещений: уровень сигнала RSSI и время прохождения сигнала FTM/RTT (IEEE 802.11mc). "
 "Первый набор получен на точках доступа с микроконтроллерами ESP32-C3, которые сами измеряют FTM, второй смартфоном Google Pixel 3. "
 "Наборы различаются стороной измерения, оборудованием, помещениями и разбиением на обучающую и тестовую части, поэтому они рассматриваются как два отдельных случая, а не как сравнение устройств. "
 f"На данных смартфона метод радиокарт по RTT дал среднюю ошибку {c(mn(RH,'ftm'))}–{c(mx(RH,'ftm'))} м против {c(mn(RH,'rss'))}–{c(mx(RH,'rss'))} м по RSSI; тестовые точки здесь лежат на той же сетке в 0,6 м от обучающих. "
 f"На данных ESP32-C3 результат не определён: FTM был лучше RSSI в одной сцене, хуже в другой и не отличался в третьей. "
 "Взвешенное объединение признаков в методе k ближайших соседей не превзошло лучший из них. "
 "Мультилатерация, для которой положения точек доступа восстанавливались по тем же калибровочным точкам, при полной калибровке на ESP32-C3 уступила радиокарте, а на смартфоне была сопоставима с ней; при пяти калибровочных точках мультилатерация по FTM оказалась точнее радиокарты в пяти сценах из шести. "
 "Для ESP32-C3 оценки положений точек доступа частью неустойчивы, и этот вывод носит предварительный характер.")
para(runs=[('Ключевые слова: ',True,False),('Wi-Fi, RSSI, FTM, RTT, IEEE 802.11mc, ESP32-C3, позиционирование в помещениях, метод радиокарт, мультилатерация, открытые данные.',False,False)])
blank()

# ---------- intro ----------
head('ВВЕДЕНИЕ')
for t in [
 "Wi-Fi удобен для позиционирования внутри зданий, потому что сеть точек доступа в них обычно уже есть [1, 2]. Чаще всего используют уровень принимаемого сигнала RSSI. "
 "Он доступен на любом приёмнике, но сильно меняется из-за многолучевого распространения и препятствий, поэтому расстояние по нему оценивается грубо. "
 "Метод радиокарт (fingerprinting), известный со времён системы RADAR [3], обходит эту трудность ценой предварительной съёмки помещения.",
 "Процедура точного измерения времени FTM (Fine Timing Measurement) вошла в стандарт IEEE 802.11-2016 [4] и сохранилась в редакции 2020 года [5]. По ней определяют время прохождения сигнала туда и обратно (RTT), а значит, и расстояние. "
 "Точность дальности FTM изучалась на открытой платформе [6] и на смартфонах [7, 8], а признаки RTT и RSS применялись для распознавания прямой видимости [9] и для переключения моделей позиционирования [10]. "
 "То, что RTT измеряет расстояние точнее RSSI, в этих работах установлено. Менее изучен вопрос, переносится ли это на дешёвые узлы ESP32-C3 [11], у которых FTM измеряется на стороне точки доступа, и на метод радиокарт, а не только на геометрические методы.",
 "Этот вопрос возник при разработке магистерской системы автора. Её узлы на ESP32-C3 пассивно принимают кадры устройств и используют только RSSI, а FTM требует активного обмена кадрами с устройством. "
 "Прежде чем добавлять в узлы активный режим FTM, нужно понять, какую точность он даёт по сравнению с RSSI. "
 "В работе это проверено на двух открытых наборах: с точками доступа на ESP32-C3 [12, 13] и со смартфоном Pixel 3 [14, 15]. "
 "Вклад статьи состоит в воспроизводимом сравнении RSSI, FTM/RTT и их взвешенного объединения по одной методике на этих наборах, включая зависимость точности от числа калибровочных точек. "
 "Собственные измерения автора в расчёты не включались."]:
    para(t)

# ---------- methods ----------
nn=R['nn_dist']
head('1. МАТЕРИАЛЫ И МЕТОДЫ')
para("Набор ESP32-C3. Набор ESP32C3 WiFi FTM RSSI [12] собран в Университете Виктории (Канада) для работы [13]. FTM и RSSI измеряются на стороне восьми точек доступа на ESP32-C3, координаты опорных точек получены лидаром и RGBD-камерой. "
     "В описании набора единицей FTM названы наносекунды, однако значения в данных лежат в пределах примерно 9·10⁴–6·10⁵, что в наносекундах соответствовало бы десяткам километров. "
     "Поэтому физическая единица поля в работе считается неизвестной: в методе радиокарт значения используются как признаки, а в мультилатерации переводятся в дальность линейной моделью с подбираемыми масштабом и смещением. "
     "Использованы три сцены с отдельными обучающей и тестовой частями: первый этаж здания ECS (ECS-1), третий этаж здания EOW во второй день записи (EOW-3) и пятый этаж EOW (EOW-5). "
     f"Тестовые точки здесь не совпадают с обучающими, медианное расстояние до ближайшей обучающей точки составляет {c(min(nn[k]['median'] for k in ESP))}–{c(max(nn[k]['median'] for k in ESP))} м. "
     "Около минуты записи в каждой точке усреднялось по окнам длительностью 1 с. Запись EOW-3 за первый день содержит только FTM и использована для проверки устойчивости во времени. "
     "На каком этаже стоят точки доступа, в наборе не указано, поэтому двумерная модель мультилатерации для него является упрощением.")
para("Набор Royal Holloway. Набор [14] записан смартфоном Google Pixel 3 (Android 9) с точками доступа Google Wifi в аудитории 15 × 14,5 м, коридоре 35 × 6 м и офисе 18 × 5,5 м; в каждой опорной точке 60 сканов RTT и RSS. "
     "В описании набора указан шаг сетки 0,6 × 0,6 м, а координаты в файлах записаны номерами ячеек, поэтому они умножены на 0,6. "
     f"Тестовые точки лежат на той же сетке, что и обучающие, и каждая находится ровно в {c(nn['rh:office']['median'],1)} м от ближайшей обучающей; это интерполяция по плотной карте, записанной в одной сессии. "
     "В коридоре координата Y принимает только два значения, так что задача там почти одномерна. Точка доступа AP1 в коридоре не слышна и исключена. "
     "Описание набора противоречиво в том, какое из помещений полностью лишено прямой видимости; в работе использован столбец меток прямой видимости из самих данных. "
     "Пропущенные значения RTT заменялись величиной, в 1,5 раза превышающей максимум обучающей выборки, а пропуски RSS значением −100 дБм.")
para("Метод радиокарт. Использован регрессор k ближайших соседей с весами, обратными расстоянию, на стандартизованных признаках: только RSSI, только FTM/RTT, их объединение с равными весами и объединение, в котором блок RSSI умножается на вес w. "
     "Число соседей k выбиралось из ряда от 1 до 300, вес w из ряда от 0,05 до 5 пятикратной перекрёстной проверкой на обучающей выборке, при которой измерения одной опорной точки не разделялись. "
     "Для проверки того, что выводы не связаны с алгоритмом, расчёт повторён методом случайного леса. "
     "Контрольными методами служили прогноз средней позиции обучающей выборки и прогноз центра обучающих точек, в которых сильнее всего слышна та же точка доступа, что и в тестовом измерении.")
para("Мультилатерация. Положения точек доступа в наборах не приведены, поэтому для каждой точки доступа по медианам измерений в калибровочных точках подбирались её координаты, масштаб и смещение линейной модели дальности FTM. "
     "Для RSSI координаты точки доступа, мощность на 1 м и показатель затухания подбирались отдельно, по самому RSSI, чтобы схема не давала FTM преимущества. "
     "Координаты ограничивались габаритами сцены с запасом 5 м; расчёт повторён с запасом 15 м, и для каждой точки доступа отмечалось, не упёрлась ли оценка в границу. "
     "Отдельно оценивалось, как ошибка меняется, если калибровать и мультилатерацию, и радиокарту по 5, 10 или 20 случайным опорным точкам (8 повторов) вместо всех.")
para("Оценка. Ошибка равна евклидову расстоянию до эталонных координат. Доверительные интервалы средней ошибки и парных разностей получены бутстрепом по опорным точкам, так как измерения одной точки зависимы. "
     "Для 18 основных парных сравнений вычислены p-значения с поправкой Холма на множественность. Расчёты выполнены на Python с библиотекой scikit-learn [16]; код и таблицы результатов автор предоставляет по запросу.")

# ---------- results ----------
head('2. РЕЗУЛЬТАТЫ')
para("Результаты метода радиокарт приведены в таблице 1, распределения ошибок на рисунке 1.", keep=True)
para('Таблица 1. Ошибка метода радиокарт, м: среднее (95%-й доверительный интервал) / медиана; k и w — выбранные параметры', align=A.CENTER, indent=False, keep=True)
def cell(s): return f"{c(s['mean'])} ({c(s['ci95'][0])}–{c(s['ci95'][1])}) / {c(s['median'])}"
rows=[]
for k in ORDER:
    v=F[k]; dev='ESP32-C3' if k.startswith('esp') else 'Pixel 3'
    rows.append([f"{dev}, {NAMES[k]}", f"{c(v['baseline_mean']['mean'])} / {c(v['baseline_strongest_ap']['mean'])}", cell(v['rss'])+f"; k={v['rss']['k']}", cell(v['ftm'])+f"; k={v['ftm']['k']}", cell(v['hybw'])+f"; k={v['hybw']['k']}", c(v['hybw']['w'],2).rstrip('0').rstrip(',')])
table(['Набор, сцена','Контроль: среднее / сильнейшая AP','RSSI','FTM/RTT','RSSI+FTM, взвеш.','w'], rows, [2.6,2.3,3.6,3.6,3.6,1.0], size=9)
blank()
hp=lambda k,p: F[k][p]['p_holm']
para(f"На данных смартфона RTT точнее RSSI во всех трёх помещениях: разность средних {c(D('rh:lecture_theatre','d_rss_ftm')['mean'])} м в аудитории, {c(D('rh:corridor','d_rss_ftm')['mean'])} м в коридоре и {c(D('rh:office','d_rss_ftm')['mean'])} м в офисе, "
     f"все три значимы и после поправки Холма ({pv(max(hp(k,'d_rss_ftm') for k in RH))}). Случайный лес дал тот же порядок: {c(min(R['rf'][k]['ftm']['mean'] for k in RH))}–{c(max(R['rf'][k]['ftm']['mean'] for k in RH))} м по RTT против {c(min(R['rf'][k]['rss']['mean'] for k in RH))}–{c(max(R['rf'][k]['rss']['mean'] for k in RH))} м по RSSI. "
     f"Авторы набора в работе [10] получили близкие значения среднеквадратичной ошибки: 0,56–0,72 м по RTT и 1,32–2,36 м по RSS; у нас она составила {c(min(F[k]['ftm']['rmse'] for k in RH))}–{c(max(F[k]['ftm']['rmse'] for k in RH))} и {c(min(F[k]['rss']['rmse'] for k in RH))}–{c(max(F[k]['rss']['rmse'] for k in RH))} м соответственно. "
     "Следует помнить, что тестовые точки этого набора находятся в 0,6 м от обучающих, поэтому абсолютные значения относятся к плотной радиокарте.")
e3=D('esp32:EOW3rdFloorDay2','d_rss_ftm'); e5=D('esp32:EOW5thFloor','d_rss_ftm'); e1=D('esp32:ECS1stFloor','d_rss_ftm')
para(f"На данных ESP32-C3 картина другая. В ECS-1 FTM точнее RSSI на {c(e1['mean'])} м, но разность незначима ({pv(e1['p'])}). "
     f"В EOW-3 разность составила {c(e3['mean'])} м, и её 90%-й доверительный интервал ({c(e3['ci90'][0])}…{c(e3['ci90'][1])} м) "
     + ("целиком лежит в пределах ±0,2 м, то есть признаки можно считать эквивалентными с этой точностью. " if (e3['ci90'][0]>-0.2 and e3['ci90'][1]<0.2) else "выходит за пределы ±0,2 м, так что эквивалентность признаков не доказана. ")
     + f"В EOW-5 RSSI значимо точнее FTM на {c(-e5['mean'])} м ({pv(e5['p_holm'])} с поправкой Холма). "
     f"Это сохраняется и для случайного леса, и при случайном выборе 5 точек доступа из 8, где средняя ошибка в EOW-5 составила {c(R['apsub']['esp32:EOW5thFloor']['rss']['mean'])} м по RSSI и {c(R['apsub']['esp32:EOW5thFloor']['ftm']['mean'])} м по FTM. "
     f"Радиокарта FTM, построенная по записи первого дня, на тестовой части второго дня дала {c(R['temporal']['day1']['mean'])} м против {c(R['temporal']['day2']['mean'])} м при обучении на втором дне, то есть за сутки точность практически не изменилась.")
para(f"С учётом поправки Холма взвешенное объединение ни в одной сцене значимо не превзошло лучший из одиночных признаков. Объединение с равными весами на смартфоне было хуже одного RTT (в аудитории на {c(-D('rh:lecture_theatre','d_ftm_hyb')['mean'])} м), "
     f"а на ESP32-C3 в EOW-3 и EOW-5 оказалось лучше одного FTM, поэтому общий вывод о нём зависит от данных. "
     "Для RSSI на данных смартфона выбранное k совпало с верхней границей ряда (300), так что оптимум там, возможно, не достигнут. Вес w на смартфоне получился малым (0,1–0,2), то есть объединение фактически сводилось к одному RTT. "
     f"Усреднение по 10 сканам в наборе смартфона снизило ошибку RTT до {c(min(R['sens'][k]['agg10']['ftm'] for k in RH),2)}–{c(max(R['sens'][k]['agg10']['ftm'] for k in RH),2)} м, а RSSI до {c(min(R['sens'][k]['agg10']['rss'] for k in RH),2)}–{c(max(R['sens'][k]['agg10']['rss'] for k in RH),2)} м, и разрыв между признаками сохранился. "
     "Замена констант для пропусков меняла среднюю ошибку не более чем на 0,06 м. "
     f"Совпадение контрольной ошибки 8,70 м в EOW-3 и EOW-5 случайно ({c(F['esp32:EOW3rdFloorDay2']['baseline_mean']['mean'],3)} и {c(F['esp32:EOW5thFloor']['baseline_mean']['mean'],3)} м).")
d.add_picture(f"{FIGDIR}/fig1_cdf.png", width=Cm(16.5)); d.paragraphs[-1].alignment=A.CENTER
para('Рисунок 1. Функции распределения ошибки метода радиокарт по сценам', align=A.CENTER, indent=False)
blank()
para("Результаты мультилатерации приведены в таблице 2 и на рисунке 2.", keep=True)
para('Таблица 2. Средняя ошибка мультилатерации при калибровке по всем обучающим точкам, м (95%-й доверительный интервал)', align=A.CENTER, indent=False, keep=True)
rows2=[]
for k in ORDER:
    v=M[k]['full']; dev='ESP32-C3' if k.startswith('esp') else 'Pixel 3'
    rows2.append([f"{dev}, {NAMES[k]}", f"{c(v['rss']['mean'])} ({c(v['rss']['ci95'][0])}–{c(v['rss']['ci95'][1])})", f"{c(v['ftm']['mean'])} ({c(v['ftm']['ci95'][0])}–{c(v['ftm']['ci95'][1])})", c(bestfp(k)),
                  f"{v['n_edge_ftm']} / {v['n_edge_rss']} из {len(v['aps'])}", f"{c(min(v['rss_n']),1)}–{c(max(v['rss_n']),1)}"])
table(['Набор, сцена','RSSI','FTM/RTT','Лучшая радиокарта','AP на границе (FTM / RSSI)','Показатель затухания n'], rows2, [2.8,3.0,3.0,2.2,2.8,2.4], size=9)
blank()
ml=lambda k,m: M[k]['full'][m]['mean']
para(f"При калибровке по всем обучающим точкам мультилатерация по FTM/RTT точнее мультилатерации по RSSI во всех сценах. На ESP32-C3 она во всех трёх сценах уступает лучшей радиокарте. "
     f"На смартфоне в аудитории и офисе мультилатерация по RTT даже немного точнее радиокарты ({c(ml('rh:lecture_theatre','ftm'))} и {c(ml('rh:office','ftm'))} против {c(bestfp('rh:lecture_theatre'))} и {c(bestfp('rh:office'))} м), а в коридоре, где точки доступа стоят почти на одной линии, заметно хуже. "
     f"На ESP32-C3 подгонка положений точек доступа по FTM упиралась в границу области у {min(M[k]['full']['n_edge_ftm'] for k in ESP)}–{max(M[k]['full']['n_edge_ftm'] for k in ESP)} из 8 точек доступа, а показатель затухания RSSI на этажах EOW получился равным "
     f"{c(min(min(M[k]['full']['rss_n']) for k in ESP[1:]),1)}–{c(max(max(M[k]['full']['rss_n']) for k in ESP[1:]),1)}, что физически неправдоподобно. "
     "Вероятная причина в том, что часть точек доступа находится вне области измерений или на другом этаже, чего двумерная модель не учитывает. Поэтому результаты мультилатерации на ESP32-C3 следует считать оценочными. "
     "У смартфона оценки положений устойчивы: при расширении границ до 15 м ошибка не изменилась.")
cv=lambda k,n,m: M[k]['curve'][str(n)][m] if str(n) in M[k]['curve'] else None
para("Рисунок 2 показывает, что сравнение зависит от затрат на калибровку. "
     f"При 5 калибровочных точках мультилатерация по FTM точнее обеих радиокарт в пяти сценах из шести (кроме коридора), например в EOW-3 ({c(cv('esp32:EOW3rdFloorDay2',5,'ml_ftm'))} против {c(min(cv('esp32:EOW3rdFloorDay2',5,'fp_rss'),cv('esp32:EOW3rdFloorDay2',5,'fp_ftm')))} м), "
     f"в EOW-5 ({c(cv('esp32:EOW5thFloor',5,'ml_ftm'))} против {c(min(cv('esp32:EOW5thFloor',5,'fp_rss'),cv('esp32:EOW5thFloor',5,'fp_ftm')))} м) и в аудитории ({c(cv('rh:lecture_theatre',5,'ml_ftm'))} против {c(min(cv('rh:lecture_theatre',5,'fp_rss'),cv('rh:lecture_theatre',5,'fp_ftm')))} м). "
     "С ростом числа калибровочных точек радиокарта догоняет мультилатерацию, а на ESP32-C3 и обгоняет её. Иначе говоря, геометрический метод с FTM выгоден, когда съёмка помещения должна быть короткой; при подробной съёмке на ESP32-C3 лучше радиокарта.")
d.add_picture(f"{FIGDIR}/fig2_calibration.png", width=Cm(16.5)); d.paragraphs[-1].alignment=A.CENTER
para('Рисунок 2. Средняя ошибка в зависимости от числа калибровочных точек (среднее по 8 случайным выборкам)', align=A.CENTER, indent=False)
blank()

# ---------- discussion ----------
head('3. ОБСУЖДЕНИЕ')
for t in [
 "Различие результатов двух наборов нельзя приписать только технологии. Наборы различаются стороной измерения FTM, оборудованием, числом точек доступа, помещениями и разбиением на обучающую и тестовую части. "
 "Проверка на 5 точках доступа из 8 и одинаковое усреднение сканов не изменили картину, но остальные различия этим не устраняются. Поэтому вывод о том, что FTM на стороне точки доступа ESP32-C3 не улучшает радиокарту, относится к одному набору и одному кампусу и требует проверки на других данных.",
 "Для смартфона преимущество RTT устойчиво к выбору алгоритма, к усреднению и к обработке пропусков и согласуется с результатами авторов набора [10]. Его величина при этом относится к плотной сетке, на которой тестовые точки расположены рядом с обучающими.",
 "Мультилатерация в этой работе не является независимым от радиокарты методом: положения точек доступа подбирались по тем же калибровочным точкам. На ESP32-C3 её практическое преимущество проявилось только при малом числе калибровочных точек. "
 "На ESP32-C3 и этот вывод предварителен из-за неустойчивых оценок положений точек доступа. Если положения точек доступа известны из плана здания, калибровка сокращается до масштаба и смещения, и такой вариант стоит проверить отдельно.",
 "Для системы автора из этого следует осторожный вывод. Пассивный режим по-прежнему опирается только на RSSI и радиокарту. Активный режим FTM на узлах ESP32-C3 может быть полезен там, где нельзя провести подробную съёмку, "
 "но FTM требует обмена кадрами с каждой точкой доступа, что ограничивает частоту обновления, число одновременно обслуживаемых устройств и энергопотребление. Эти затраты в работе не оценивались.",
 "Ограничения работы: один смартфон и одна модель точек доступа в каждом наборе, одно здание или кампус на набор, только неподвижные устройства, неизвестная единица поля FTM в наборе ESP32-C3 и неизвестное положение его точек доступа."]:
    para(t)
head('ЗАКЛЮЧЕНИЕ')
para("В работе по одной методике сравнены RSSI и FTM/RTT на двух открытых наборах реальных измерений, которые рассматриваются как отдельные случаи. "
     f"Для смартфона с RTT метод радиокарт по RTT дал ошибку {c(mn(RH,'ftm'))}–{c(mx(RH,'ftm'))} м против {c(mn(RH,'rss'))}–{c(mx(RH,'rss'))} м по RSSI, то есть почти вдвое и более меньше, при тестовых точках в 0,6 м от обучающих. "
     "Для FTM на стороне точек доступа ESP32-C3 результат не определён: в одной сцене FTM лучше, в другой хуже, в третьей разницы нет. "
     "Взвешенное объединение признаков не превзошло лучший из них. Мультилатерация по FTM точнее мультилатерации по RSSI; на ESP32-C3 она выигрывает у радиокарты лишь при малом числе калибровочных точек, на смартфоне сопоставима с ней. "
     "Следующий шаг — собственные измерения FTM с узлами ESP32-C3 при известных положениях точек доступа.")
blank()
head('СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ')
refs=[
 "Zafari F., Gkelias A., Leung K. K. A Survey of Indoor Localization Systems and Technologies // IEEE Communications Surveys & Tutorials. – 2019. – Vol. 21, № 3. – P. 2568–2599. – DOI: 10.1109/COMST.2019.2911558",
 "Mendoza-Silva G. M., Torres-Sospedra J., Huerta J. A Meta-Review of Indoor Positioning Systems // Sensors. – 2019. – Vol. 19, № 20. – Art. 4507. – DOI: 10.3390/s19204507",
 "Bahl P., Padmanabhan V. N. RADAR: an in-building RF-based user location and tracking system // Proceedings IEEE INFOCOM 2000. – Vol. 2. – P. 775–784. – DOI: 10.1109/INFCOM.2000.832252",
 "IEEE Std 802.11-2016. IEEE Standard for Information Technology – Telecommunications and Information Exchange between Systems – Local and Metropolitan Area Networks – Specific Requirements – Part 11: Wireless LAN MAC and PHY Specifications. – IEEE, 2016.",
 "IEEE Std 802.11-2020. IEEE Standard for Information Technology – Telecommunications and Information Exchange between Systems – Local and Metropolitan Area Networks – Specific Requirements – Part 11: Wireless LAN MAC and PHY Specifications. – IEEE, 2021.",
 "Ibrahim M., Liu H., Jawahar M., Nguyen V., Gruteser M., Howard R., Yu B., Bai F. Verification: Accuracy Evaluation of WiFi Fine Time Measurements on an Open Platform // Proceedings of the 24th Annual International Conference on Mobile Computing and Networking (MobiCom '18). – 2018. – P. 417–427. – DOI: 10.1145/3241539.3241555",
 "Yu Y., Chen R., Liu Z. et al. Wi-Fi Fine Time Measurement: Data Analysis and Processing for Indoor Localisation // Journal of Navigation. – 2020. – Vol. 73, № 5. – P. 1106–1128. – DOI: 10.1017/S0373463320000193",
 "Orfanos M., Perakis H., Gikas V., Retscher G., Mpimis T., Spyropoulou I., Papathanasopoulou V. Testing and Evaluation of Wi-Fi RTT Ranging Technology for Personal Mobility Applications // Sensors. – 2023. – Vol. 23, № 5. – Art. 2829. – DOI: 10.3390/s23052829",
 "Feng X., Nguyen K. A., Luo Z. WiFi Access Points Line-of-Sight Detection for Indoor Positioning Using the Signal Round Trip Time // Remote Sensing. – 2022. – Vol. 14, № 23. – Art. 6052. – DOI: 10.3390/rs14236052",
 "Feng X., Nguyen K. A., Luo Z. A dynamic model switching algorithm for WiFi fingerprinting indoor positioning // Proceedings of the 13th International Conference on Indoor Positioning and Indoor Navigation (IPIN). – Nuremberg, 2023. – 6 p.",
 "Espressif Systems. ESP-IDF: Wi-Fi FTM example. – URL: https://github.com/espressif/esp-idf/blob/master/examples/wifi/ftm/README.md (дата обращения: 10.12.2026).",
 "Yuen B., Bie Y., Cairns D., Harper G., Xu J., Dong X., Lu T. ESP32C3 WiFi FTM RSSI Indoor Localization [Data set]. – Zenodo, 2024. – DOI: 10.5281/zenodo.10883013",
 "Yuen B., Bie Y., Cairns D., Harper G., Xu J., Chang C., Dong X., Lu T. Wi-Fi and Bluetooth Contact Tracing Without User Intervention // IEEE Access. – 2022. – Vol. 10. – P. 91027–91044. – DOI: 10.1109/ACCESS.2022.3201645",
 "Feng X., Nguyen K. A., Luo Z. WiFi RSS & RTT dataset with different LOS conditions for indoor positioning [Data set]. – Zenodo, 2024. – DOI: 10.5281/zenodo.11558792",
 "Feng X., Nguyen K. A., Luo Z. A Wi-Fi RSS-RTT Indoor Positioning Model Based on Dynamic Model Switching Algorithm // IEEE Journal of Indoor and Seamless Positioning and Navigation. – 2024. – Vol. 2. – P. 151–165. – DOI: 10.1109/JISPIN.2024.3385356",
 "Pedregosa F., Varoquaux G., Gramfort A. et al. Scikit-learn: Machine Learning in Python // Journal of Machine Learning Research. – 2011. – Vol. 12. – P. 2825–2830.",
]
for i,t in enumerate(refs,1): para(f"{i}. {t}", indent=False)
d.core_properties.author='Оналбеков Н.Д.'
d.save(OUT); print('ok')
