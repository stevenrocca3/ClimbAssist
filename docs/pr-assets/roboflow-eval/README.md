# Roboflow evaluation image comparisons

Visual evidence for PR #51. Manual annotation colors denote object classes; application prediction colors denote estimated hold colors. Browser screenshots are qualitative evidence and may differ from the benchmark inputs.

| Wall | Raw | Manual bounding boxes | Model predictions |
|---|---|---|---|
| mixed | ![Original](holds-raw/mixed-holds-raw.png) | ![Manual](holds-manual/mixed-holds-manual-bounding.png) | ![Prediction](holds-predicted/mixed-holds-predicted.png) |
| gray | ![Original](holds-raw/gray-holds-raw.png.png) | ![Manual](holds-manual/gray-holds-manual-bounding.png) | ![Prediction](holds-predicted/gray-holds-predicted.png) |
| yellow-blue | ![Original](holds-raw/yellow-blue-holds-raw.png) | ![Manual](holds-manual/yellow-blue-holds-manual-bounding.png) | ![Prediction](holds-predicted/yellow-blue-holds-predicted.png) |
| yellow-green | ![Original](holds-raw/yellow-green-holds-raw.png) | ![Manual](holds-manual/yellow-green-holds-manual-bounding.png) | ![Prediction](holds-predicted/yellow-green-holds-predicted.png) |

The four-image benchmark (confidence 0.50, class-aware IoU 0.50) achieved hold precision 96.1%, recall 84.1%, F1 89.7%; volume precision 75.0%, recall 85.7%, F1 80.0%. Transparent holds were excluded. These results do not establish the original 20-image acceptance criterion.
