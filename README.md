# MedVerify 🔎

A WhatsApp bot that checks health claims against published research.

![tests](https://github.com/sweta017/medverify/actions/workflows/tests.yml/badge.svg)

## How it works
```mermaid
flowchart LR
  A[WhatsApp message] --> B[Signed webhook]
  B --> C[AI finds the claim]
  C --> D[Europe PMC search]
  D --> E[AI compares claim and abstracts]
  E --> F[Verdict with source links]
```

## Safety design
- No verdict without a source returned by the search
- Webhook signature check, rate limit, blocked internal links
- The app does not save messages or phone numbers

## Limitations
- Reads only a few abstracts, not full papers, and can be wrong
- Does not yet check WHO or national guidelines
- No images, audio or video; social media links cannot be read
- Gemini free tier may use submitted text to improve Google products
- Not medical advice

## Run
See [SETUP.md](SETUP.md).
