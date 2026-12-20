"""Manual Gemini connectivity check. This is intentionally not auto-collected by pytest."""


def main():
    from app.chat.gemini import ask_gemini

    print(ask_gemini("What is Artificial Intelligence?"))


if __name__ == "__main__":
    main()
