# voca-audio3 — 0505.co.kr 단어장 녹음 음원 (3)

2026-12-30 이후 새로 만드는 단어장의 녹음. GitHub Pages로 공개.
저장소 하나에 1GB 한도라 나눔: 0505 VOCA 1~4권 = voca-audio · 워드마스터 하이스트까지의 단어장 = voca-audio2 (약 864MB, 새 책 넣지 않음).

- 강마다 `<책>_uNN.json`(단어별 구간 초) + 10단어 조각 `<책>_uNN_cKK_en.mp3`(영어, Kokoro Heart) · `<책>_uNN_cKK_kr.mp3`(한국어 뜻, MeloTTS 한국어)
- `jobs/`에 강별 요청을 넣고 푸시하면 Actions(voca-tts.yml)가 녹음해 `audio/`에 바로 넣는다. 시간 한도에 걸리면 스스로 다시 실행.
- 요청은 home2 `_seoro_tools/voca_rec.py job <단어장.html> <이 저장소> all`, 단어장 쪽 연결은 `voca_rec.py set-all <단어장.html> <이 저장소>`.
