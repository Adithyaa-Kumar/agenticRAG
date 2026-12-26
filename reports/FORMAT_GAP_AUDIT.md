# FORMAT-GAP AUDIT (released outputs, no model calls)

| comparison | answer prompts | n | EM | contains | format gap [95%] | flagged |
|---|---|---|---|---|---|---|
| 2606.21553 plain -> full | different | 5000 | 43.1 -> 53.2 | 66.2 -> 59.1 | +17.2 [16.0, 18.4] | yes |
| 2606.21553 plain -> hybrid | different | 5000 | 43.1 -> 55.0 | 66.2 -> 61.1 | +17.0 [15.7, 18.1] | yes |
| 2606.21553 plain -> steps_1 | different | 5000 | 43.1 -> 46.1 | 66.2 -> 51.3 | +17.9 [16.7, 19.1] | yes |
| 2606.21553 steps_1 -> steps_2 | same | 5000 | 46.1 -> 52.9 | 51.3 -> 58.8 | -0.7 [-1.2, -0.2] | no |
| 2606.21553 full -> hybrid | same | 5000 | 53.2 -> 55.0 | 59.1 -> 61.1 | -0.2 [-0.6, 0.2] | no |
| Liverpool single -> baseline_b | same | 1000 | 36.9 -> 45.2 | 42.9 -> 53.6 | -2.4 [-3.7, -1.2] | no |
| Liverpool single -> ablation_1 | same | 1000 | 36.9 -> 44.3 | 42.9 -> 52.0 | -1.7 [-2.9, -0.6] | no |
| Liverpool single -> main_system | same | 1000 | 36.9 -> 42.3 | 42.9 -> 49.6 | -1.3 [-2.5, -0.1] | no |
| Adaptive-RAG gpt hotpotqa single -> multi | same | 500 | 39.6 -> 45.8 | 44.6 -> 51.6 | -0.8 [-2.8, 1.2] | no |
| Adaptive-RAG gpt 2wikimultihopqa single -> multi | same | 500 | 42.0 -> 46.0 | 49.8 -> 59.0 | -5.2 [-7.8, -2.8] | no |
| Adaptive-RAG gpt musique single -> multi | same | 500 | 13.4 -> 20.2 | 17.2 -> 26.2 | -2.2 [-4.2, -0.2] | no |
| Adaptive-RAG flan_t5_xl hotpotqa single -> multi | same | 500 | 34.4 -> 44.6 | 36.4 -> 47.0 | -0.4 [-1.4, 0.6] | no |
| Adaptive-RAG flan_t5_xl 2wikimultihopqa single -> multi | same | 500 | 40.0 -> 47.0 | 41.0 -> 53.0 | -5.0 [-7.2, -3.0] | no |
| Adaptive-RAG flan_t5_xl musique single -> multi | same | 500 | 11.8 -> 20.6 | 12.8 -> 22.2 | -0.6 [-1.6, 0.4] | no |
| Adaptive-RAG flan_t5_xxl hotpotqa single -> multi | same | 500 | 37.6 -> 47.0 | 39.6 -> 49.4 | -0.4 [-1.4, 0.6] | no |
| Adaptive-RAG flan_t5_xxl 2wikimultihopqa single -> multi | same | 500 | 44.4 -> 54.2 | 45.8 -> 61.8 | -6.2 [-8.6, -4.0] | no |
| Adaptive-RAG flan_t5_xxl musique single -> multi | same | 500 | 14.2 -> 17.4 | 15.4 -> 19.0 | -0.4 [-1.2, 0.4] | no |
| SIGIR-26 hotpotqa standard_rag -> standard_prompting | different | 500 | 26.2 -> 29.6 | 37.2 -> 31.6 | +9.0 [6.2, 11.8] | yes |
| SIGIR-26 hotpotqa standard_rag -> cot | different | 500 | 26.2 -> 24.0 | 37.2 -> 27.6 | +7.4 [4.8, 10.0] | yes |
| SIGIR-26 hotpotqa standard_rag -> react | different | 500 | 26.2 -> 25.8 | 37.2 -> 28.6 | +8.2 [5.4, 11.0] | yes |
| SIGIR-26 hotpotqa standard_rag -> self-ask | different | 500 | 26.2 -> 15.2 | 37.2 -> 23.0 | +3.2 [-0.2, 6.6] | no |
| SIGIR-26 hotpotqa standard_rag -> flare | different | 500 | 26.2 -> 27.4 | 37.2 -> 39.6 | -1.2 [-4.4, 2.2] | no |
| SIGIR-26 hotpotqa standard_rag -> ircot | different | 500 | 26.2 -> 25.6 | 37.2 -> 31.6 | +5.0 [2.0, 8.2] | yes |
| SIGIR-26 hotpotqa standard_rag -> metarag | different | 500 | 26.2 -> 33.2 | 37.2 -> 41.0 | +3.2 [0.4, 6.2] | yes |
| SIGIR-26 2wiki standard_rag -> standard_prompting | different | 500 | 24.0 -> 26.4 | 30.6 -> 28.0 | +5.0 [2.8, 7.4] | yes |
| SIGIR-26 2wiki standard_rag -> cot | different | 500 | 24.0 -> 25.8 | 30.6 -> 26.2 | +6.2 [4.2, 8.4] | yes |
| SIGIR-26 2wiki standard_rag -> react | different | 500 | 24.0 -> 23.6 | 30.6 -> 27.4 | +2.8 [0.8, 5.0] | yes |
| SIGIR-26 2wiki standard_rag -> self-ask | different | 500 | 24.0 -> 19.8 | 30.6 -> 23.8 | +2.6 [-0.2, 5.4] | no |
| SIGIR-26 2wiki standard_rag -> flare | different | 500 | 24.0 -> 23.4 | 30.6 -> 32.0 | -2.0 [-5.0, 1.0] | no |
| SIGIR-26 2wiki standard_rag -> reflexion | different | 500 | 24.0 -> 19.4 | 30.6 -> 30.6 | -4.6 [-7.8, -1.4] | no |
| SIGIR-26 2wiki standard_rag -> metarag | different | 500 | 24.0 -> 27.6 | 30.6 -> 32.0 | +2.2 [-0.2, 4.8] | no |

same prompts: 14 comparisons, format gap -6.2 to -0.2, flagged 0/14

different prompts: 17 comparisons, format gap -4.6 to +17.9, flagged 11/17

The flag rule was fixed after seeing the 'same' rows and 2606.21553, and before reading the prompts behind the SIGIR-26 rows. Only the SIGIR-26 rows are a blind test.

## Is 'contains' a fair stand-in for correct? Published human judgments (EVOUNA)

| data | system | n | words | humans | exact match | contains | contains: precision | recall |
|---|---|---|---|---|---|---|---|---|
| NQ | fid | 3019 | 2 | 69.0 | 56.1 | 58.7 | 0.998 | 0.850 |
| NQ | gpt35 | 3020 | 23 | 65.5 | 2.7 | 49.6 | 0.997 | 0.755 |
| NQ | chatgpt | 3020 | 28 | 73.0 | 1.5 | 56.9 | 0.964 | 0.752 |
| NQ | gpt4 | 3020 | 20 | 78.8 | 0.0 | 60.5 | 0.997 | 0.765 |
| NQ | newbing | 3019 | 37 | 79.9 | 0.0 | 54.3 | 0.974 | 0.662 |
| TQ | fid | 1938 | 2 | 81.5 | 71.7 | 73.1 | 0.999 | 0.896 |
| TQ | gpt35 | 1938 | 12 | 78.4 | 22.9 | 70.2 | 1.000 | 0.895 |
| TQ | chatgpt | 1938 | 13 | 84.4 | 7.5 | 75.9 | 1.000 | 0.899 |
| TQ | gpt4 | 1938 | 13 | 90.2 | 3.8 | 81.0 | 0.997 | 0.895 |
| TQ | newbing | 1938 | 55 | 89.6 | 0.0 | 76.7 | 0.991 | 0.849 |

system pairs ranked against the humans: exact match 17/20, contains 4/20
