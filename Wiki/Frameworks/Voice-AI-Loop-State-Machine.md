---
title: Voice AI Loop & State Machine
type: framework
created: 2026-08-16
updated: 2026-08-16
owner: AI Architecture
status: verified
tags: [voice-ai, realtime, architecture]
sources:
  - "[[RAW/Projects/Cadence-Seedance-Production-Kit.md]]"
stale_after: 90d
---

# Voice AI Loop & State Machine

A production blueprint for low-latency conversational audio streaming.

## Pipeline Sequence
1. **Audio Ingestion & VAD**: WebRTC / WebSocket PCM audio capture with Voice Activity Detection.
2. **Streaming STT**: Incremental speech-to-text token transcription.
3. **Turn-Taking & Interruption Arbiter**: State machine determining user barge-in vs. trailing thought.
4. **Streaming LLM**: Low-latency token generation with tool grounding.
5. **Streaming TTS**: Chunked audio synthesis streamed directly back to the client.

## Related Concepts
- [[Claude Skills Architecture]]
- [[sop-deal-lead-evaluation]]
- [[Cadence-Seedance-Pipeline]]
