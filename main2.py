import getpass
import socket
import argparse
import os


class SimpleCLI:
    def __init__(self, vfs_path, script_path):
        self.running = True
        self.username = getpass.getuser()
        self.hostname = socket.gethostname()
        self.vfs_path = vfs_path
        self.script_path = script_path

    def get_prompt(self):
        return f"{self.username}@{self.hostname}:~$ "

    def error_handler(self, str, cnt):
        return len(str) == cnt

    def cd(self, args):
        print(f"cd: {args}")

    def ls(self, args):
        print(f"ls: {args}")

    def parser(self, user_input):
        line = user_input.strip().split()
        if not line:
            return None, []
        command = line[0]
        args = line[1:]
        return command, args

    def exit(self):
        self.running = False

    def execute_command(self, user_input, from_script=False):
        command, args = self.parser(user_input)

        if command is None:
            return

        if from_script:
            print(self.get_prompt() + user_input)

        if command == "ls":
            self.ls(args)
        elif command == "cd":
            self.cd(args)
        elif command == "exit":
            self.exit()
        else:
            print(f"Command not found: {command}")

    def run_script(self):
        if not os.path.exists(self.script_path):
            print(f"Startup script not found: {self.script_path}")
            return

        with open(self.script_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    self.execute_command(line, from_script=True)
                except Exception as e:
                    print(f"Error while executing script line: '{line}' -> {e}")

    def run(self):
        print("=== Debug info: emulator started with parameters ===")
        print(f"VFS path: {self.vfs_path}")
        print(f"Startup script path: {self.script_path}")
        print("====================================================\n")

        self.run_script()

        while self.running:
            user_input = input(self.get_prompt())
            self.execute_command(user_input)


def main():
    parser = argparse.ArgumentParser(description="Simple CLI emulator")
    parser.add_argument(
        "--vfs", required=True, help="Path to the physical location of VFS"
    )
    parser.add_argument(
        "--script", required=True, help="Path to the startup script"
    )

    args = parser.parse_args()

    cli = SimpleCLI(vfs_path=args.vfs, script_path=args.script)
    cli.run()


if __name__ == "__main__":
    main()
