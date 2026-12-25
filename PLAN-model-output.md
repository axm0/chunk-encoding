# Plan: uncompressed output straight from the model
A plan only. Nothing has been downloaded or run.

**Model.** Self Forcing, chunk-wise DMD version: the model behind the AI clips used so far. It makes 81 frames at 832x480 and 16 fps, 9 frames first and then 12 at a time.

| Part | Version | Licence | Size |
|---|---|---|---:|
| Code | `guandeh17/Self-Forcing` 33593df | Apache 2.0 | small |
| `checkpoints/self_forcing_dmd.pt` | `gdhe17/Self-Forcing` 2f8b779 | Apache 2.0 | 5.68 GB |
| Text encoder, umt5-xxl | `Wan-AI/Wan2.1-T2V-1.3B` 37ec512 | Apache 2.0 | 11.36 GB |
| Video decoder and tokenizer | same | Apache 2.0 | 0.53 GB |
| Base Wan weights | same | Apache 2.0 | 5.68 GB |

23.2 GB in all, or 17.6 GB if the model is built from its config file, because its weights are replaced by the checkpoint anyway. PyTorch and the rest add roughly 3 to 5 GB.
No file may be over 300 MB in one piece, so fetch 250 MB ranges and check each whole file against the SHA-256 that Hugging Face lists. Today's downloads on that PC ran at about 3 to 8 MB/s, so allow 40 to 100 minutes.

**Does it fit 16 GB?** Probably, but the authors only tested 24 GB and up.
- Weights in 16-bit: 2.8 GB. Attention memory for 81 frames: 32,760 tokens x 1,536 x 2 x 2 bytes x 30 layers = 6.0 GB. With working space, about 10 GB.
- The text encoder (11.4 GB) is the risk. Encode all 30 prompts first, save them, and unload it. The code can also move it over piece by piece.
- The video decoder needs several GB more. Save the raw model output, free the attention memory, and decode afterwards.
- Windows itself uses about 1.4 GB of the card.

**How long?** The paper reports 17 frames a second on an H100. This card is several times slower, so expect 2 to 4 frames a second: 20 to 40 seconds a clip, plus decoding. That is about an hour for 30 clips, including loading. This is an estimate; time the first clip and stop if it takes over five minutes.

**Steps**
1. Ask the main agent for the card, and hold `~/gpu.lock` for each stage.
2. Use the same 30 prompts (`names.txt`, full text in the repo's `prompts/vbench/all_dimension_extended.txt`) and seed 0. The clips won't match the old ones exactly, because the card and versions differ. One file name fits two prompts, so pick that one by eye.
3. Replace `write_video`, which compresses, with raw 8-bit 4:2:0 frames: 48.5 MB a clip, 1.5 GB in all. Record the conversion command.
4. Check that each file has 81 frames, look at a few by eye, then run `parts/run.py`, `match/match.py` and `first/run.py` unchanged.

**Pass rule, set now.** Batches of 12 save at least 5% at equal measured CPU time on VMAF and on SSIM, with the 95% interval above zero, with no cap and with a 1 s buffer.
