import getpass
import socket

class SimpleCLI:
    def __init__(self):
        self.running = True
        self.username = getpass.getuser()
        self.hostname = socket.gethostname()
    
    def get_prompt(self):
        return f"{self.username}@{self.hostname}:~$ "

    def error_handler(str, cnt):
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

    def run(self):
        while self.running:
            user_input = input(self.get_prompt())

            command, args = self.parser(user_input)
                
            if command is None:
                continue
            
            if command == "ls":
                self.ls(args)
            elif command == "cd":
                self.cd(args)
            elif command == "exit":
                self.exit()
            else:
                print(f"Command not found: {command}")

def main():
    cli = SimpleCLI()
    cli.run()

if __name__ == "__main__":
    main()