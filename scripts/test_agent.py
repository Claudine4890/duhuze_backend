"""
Chat with the Duhuze agent in the terminal (no voice, no browser).

    python -m scripts.test_agent

Type like a farmer. Ctrl+C to stop.
"""

from app.ai.agent import make_conversation


def main():

    agent = make_conversation()

    print("DUHUZE:", agent.start())

    while True:

        try:
            message = input("\nUMUHINZI: ")
        except (KeyboardInterrupt, EOFError):
            print("\nByarangiye.")
            break

        print("DUHUZE:", agent.process_message(message))

        if agent.end_requested:
            print("\n(Umuhinzi yasoje ikiganiro.)")
            break


if __name__ == "__main__":
    main()