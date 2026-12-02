## Summary
Replace OpenCV object detection with local pretrained Roboflow
climbing-holds-and-volumes-dricw/1. The API schema and React frontend
remain unchanged. OpenCV remains only for coarse color estimation.
Model weights are loaded in a second Python environment, via a localhost-only
worker; photographs are never sent to the hosted Roboflow API.

## Before merging
- [ ] Start the worker on an M2 Pro with locally cached model
- [ ] Confirm real FastAPI upload and React hold selection
- [ ] Confirm volume handling and color groups
- [ ] Run backend tests, frontend lint and build
- [ ] Add four hand-annotated image/YOLO pairs from the supplied ZIP
- [ ] Calculate IoU-based precision, recall, F1 on those four images
- [ ] Verify licensing and no committed secrets/weights

## AI assistance
ChatGPT produced the adapter, worker, tests and docs. Human review
and CS 1530 prompt disclosure are required.
