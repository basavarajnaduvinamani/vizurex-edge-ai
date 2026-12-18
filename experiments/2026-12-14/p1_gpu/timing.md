# DINOv2 timing

| model | size | grid | precision | embed_ms median | embed_ms p95 | gpu_forward_ms median | gpu_forward_ms p95 | peak MB | notes |
|---|---|---|---|---|---|---|---|---|---|
| ViT-S | 224 | not run | fp32 | not run | not run | not run | not run | not run | failed: Cannot send a request, as the client has been closed. |
| ViT-S | 448 | not run | fp32 | not run | not run | not run | not run | not run | failed: Cannot send a request, as the client has been closed. |
| ViT-B | 224 | not run | fp32 | not run | not run | not run | not run | not run | failed: Cannot send a request, as the client has been closed. |
| ViT-B | 448 | not run | fp32 | not run | not run | not run | not run | not run | failed: Cannot send a request, as the client has been closed. |
| ViT-S | 224 | not run | CPU, 4 threads | not run | not run | not run | not run | not run | failed: Cannot send a request, as the client has been closed. |
| ViT-S | 448 | not run | CPU, 4 threads | not run | not run | not run | not run | not run | failed: Cannot send a request, as the client has been closed. |

ViT-S 448 fp32 fits at batch 1: not run

ViT-B 448 fp32 fits at batch 1: not run
