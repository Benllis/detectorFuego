# Evaluación de los modelos de fuego y humo

Mide cuántas imágenes con fuego/humo detectan los modelos (`..\models\modelo_a_fire.onnx` y `modelo_b_smoke.onnx`)
y cuántas "falsas alarmas" dan en imágenes sin nada, usando el mismo recorte por recuadros que el panel de cámaras.
**No entrena nada**: solo mide, para elegir umbrales con datos y documentar el rendimiento.

## Pasos (PowerShell)
```
cd C:\proyectos\FireWatch\evaluacion_modelos
& "$HOME\.venv-camara\Scripts\Activate.ps1"
pip install huggingface_hub
python descargar_datasets.py
python evaluar_modelos.py --yolo datos\fog_fire_detection\test --max 300
```
`--max 300` toma hasta 300 imágenes por grupo (con fuego, con humo, sin nada) para que no demore.

## Tus propias imágenes (casos difíciles)
Crea estas carpetas y mete las imágenes:
```
datos\mis_imagenes\fuego\        llamas sin humo notorio
datos\mis_imagenes\humo\         humo sin llamas visibles
datos\mis_imagenes\fuego_humo\   ambos
datos\mis_imagenes\nada\         NEGATIVOS engañosos: atardeceres, luces, niebla, vapor, nubes, objetos rojos
python evaluar_modelos.py --carpetas datos\mis_imagenes
```

## Otros datasets (descarga manual)
- **D-Fire**: imágenes en Google Drive, enlace en el README de https://github.com/gaia-solutions-on-demand/DFireDataset (formato YOLO). Tiene ~9 800 imágenes sin fuego ni humo, buenas como negativos.
- **FASDD / Roboflow**: requiere cuenta; exportar en formato "YOLOv8" y usar `--yolo <carpeta>\test`.
- **FIgLib / HPWREN** (cámaras fijas de torres, el caso más parecido al proyecto): https://wifire-data.sdsc.edu/dataset/hpwren-fire-ignition-library

## Cómo leer los resultados
Para cada umbral: **aciertos** = % de imágenes con el objeto donde se detecta algo; **falsas** = % de imágenes sin nada donde igual se detecta algo.
Se elige el umbral donde las falsas son aceptables. Marca "actual del panel" = 0,35 fuego / 0,55 humo.

## Advertencias para el informe
- **Solapamiento con el entrenamiento:** si los modelos se entrenaron con datos que también están en el dataset de evaluación, los resultados salen demasiado buenos. Confirmar con Benja con qué se entrenó y evaluar con fuentes distintas.
- **Licencias:** revisar la de cada dataset (fog_fire_detection indica cc-by-4.0 en metadatos y MIT en el texto).
- La carpeta `datos\` no se sube a git (ver `.gitignore`).

## Evaluar a 640 px (¿mejora con más resolución?)
Los `.onnx` de `..\models` están exportados **fijos a 416 px**, que es lo que usa el panel. Para medir a 640 hay que re-exportarlos desde los `.pt` (los de `..\models` no se tocan: el script exporta una copia en `..\models_640`).
```
pip install ultralytics                       # solo si el entorno no lo tiene
python exportar_640.py                        # crea ..\models_640\modelo_a_fire.onnx y modelo_b_smoke.onnx
python evaluar_modelos.py --yolo datos\fog_fire_detection\test --max 300 --modelos ..\models_640 --sz 640
python comparar_resultados.py resultados_evaluacion.csv resultados_evaluacion_640.csv
```
- Usa **las mismas imágenes** que la corrida a 416 (mismo `--yolo` y `--max`: la muestra tiene semilla fija) para que la comparación sea justa; `comparar_resultados.py` solo compara las imágenes presentes en ambos CSV.
- Cada tamaño escribe su propio CSV (`resultados_evaluacion.csv` para 416, `resultados_evaluacion_640.csv` para 640): una corrida nueva no pisa la anterior.
- Si pides `--sz 640` con los modelos de 416, el script se detiene con un aviso en vez de evaluar "a 640" algo que en realidad corre a 416.
- Mejorar a 640 solo importaría si además el panel (`SZ = 416` en `main_multicamera.py`) pasa a 640; eso es más lento por cuadro. Con unos cientos de imágenes por grupo la incertidumbre es de 3 a 5 puntos: una diferencia menor que eso no es una mejora.
- Pruebas de estos scripts: `python test_evaluacion.py`.
