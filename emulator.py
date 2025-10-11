import argparse
import getpass
import os
import socket


class VFSLoadError(Exception):
    """Специальное исключение для ошибок при загрузке VFS."""


class SimpleCLI:
    def __init__(self, vfs_path, script_path):
        self.running = True
        self.username = getpass.getuser()
        self.hostname = socket.gethostname()

        # vfs_path: путь к директории на диске, которая будет использоваться
        self.vfs_source_path = vfs_path

        # vfs_root будет хранить дерево VFS в памяти. До загрузки — None.
        self.vfs_root = None

        # Хранится в виде списка компонент пути относительно корня VFS.
        self.vfs_cwd = []

        self.script_path = script_path

    def get_prompt(self):
        return f"{self.username}@{self.hostname}:~{'/' + '/'.join(self.vfs_cwd) if self.vfs_cwd else ''}$ "

    def error_handler(self, s, cnt):
        return len(s) == cnt





    def parser(self, user_input):
        line = user_input.strip().split()
        if not line:
            return None, []
        command = line[0]
        args = line[1:]
        return command, args

    def exit(self):
        self.running = False

    def _read_file_content(self, fullpath):
        # Попытаться прочитать файл как utf-8 текст. Если не получается — пометить как бинарный.
        # Возвращает (content, is_binary).
        try:
            with open(fullpath, "r", encoding="utf-8") as f:
                return f.read(), False
        except UnicodeDecodeError:
            # Файл бинарный — читаем как bytes и сохраняем как bytes
            with open(fullpath, "rb") as f:
                return f.read(), True

    def _build_vfs_tree(self, source_dir, current_depth=0, max_depth=1000):
        if current_depth > max_depth:
            raise VFSLoadError(f"VFS too deep (over {max_depth} levels)")

        if not os.path.exists(source_dir):
            raise VFSLoadError(f"VFS source not found: {source_dir}")
        if not os.path.isdir(source_dir):
            # Некорректный формат VFS: ожидается директория
            raise VFSLoadError(f"VFS source must be a directory: {source_dir}")

        node = {"type": "dir", "children": {}}

        try:
            for entry in sorted(os.listdir(source_dir)):
                full = os.path.join(source_dir, entry)
                # Игнорируем симлинки и специальные файлы — решаем, что это "неверный формат"
                if os.path.islink(full):
                    # считаем это некорректным форматом для простоты
                    raise VFSLoadError(f"VFS contains symlink (unsupported): {full}")
                if os.path.isdir(full):
                    # рекурсивно строим дерево
                    node["children"][entry] = self._build_vfs_tree(full, current_depth + 1, max_depth)
                elif os.path.isfile(full):
                    content, is_binary = self._read_file_content(full)
                    node["children"][entry] = {"type": "file", "content": content, "binary": is_binary}
                else:
                    # неизвестный тип файла -> считаем это ошибкой формата
                    raise VFSLoadError(f"VFS contains unsupported file type: {full}")
        except OSError as e:
            # если при обходе директории произошла системная ошибка (например, нет прав доступа)
            raise VFSLoadError(f"OS error while building VFS: {e}")

        return node

    def load_vfs(self):
        try:
            self.vfs_root = self._build_vfs_tree(self.vfs_source_path)
            # После успешной загрузки cwd устанавливаем в корень
            self.vfs_cwd = []
            print(f"VFS loaded from: {self.vfs_source_path}")
        except VFSLoadError as e:
            print(f"Error loading VFS: {e}")
            raise

    def _get_vfs_node(self, path_components):
        # Вернуть узел VFS по списку компонент пути. Если не найден — вернуть None

        node = self.vfs_root
        for comp in path_components:
            if node is None or node.get("type") != "dir":
                return None
            node = node["children"].get(comp)
        return node

    def ls(self, args):

        target_components = []
        if args:
            p = args[0]
            if p.startswith("/"):
            # абсолютный путь внутри VFS (корень = /)
            # разделяем, удаляя /
                target_components = [c for c in p.split("/") if c]
            else:
                target_components = list(self.vfs_cwd) + [c for c in p.split("/") if c]
        else:
            target_components = list(self.vfs_cwd)

        node = self._get_vfs_node(target_components)
        if node is None:
            print(f"vfs_ls: path not found: {'/' + '/'.join(target_components) if target_components else '/'}")
            return
        if node.get("type") != "dir":
            print(f"vfs_ls: not a directory: {'/' + '/'.join(target_components)}")
            return
        # выводим имитацию содержимого
        names = sorted(node["children"].keys())
        print(" ".join(names))

    def cd(self, args):
        if not args:
            # перейти в корень
            self.vfs_cwd = []
            return

        p = args[0]

        if p == "..":
            # Просто подняться на уровень выше
            if self.vfs_cwd:
                self.vfs_cwd.pop()
            return

        if p.startswith("/"):
            # Абсолютный путь - берем как есть
            new_components = [c for c in p.split("/") if c]
        else:
            # Относительный путь - добавляем к текущему
            new_components = list(self.vfs_cwd) + [c for c in p.split("/") if c]

        # Проверяем существование директории
        node = self._get_vfs_node(new_components)
        if node is None or node.get("type") != "dir":
            print(f"cd: no such directory: {p}")
            return

        self.vfs_cwd = new_components



    def tail(self, args):
        if not args:
            print("Usage: tail <path> [N]")
            return

        path = args[0]
        n = 10
        if len(args) > 1:
            try:
                n = int(args[1])
            except ValueError:
                print("tail: N must be an integer")
                return

        if path.startswith("/"):
            path_components = [c for c in path.split("/") if c]
        else:
            path_components = list(self.vfs_cwd) + [c for c in path.split("/") if c]

        node = self._get_vfs_node(path_components)
        if node is None:
            print(f"tail: file not found: {path}")
            return
        if node.get("type") != "file":
            print(f"tail: not a file: {path}")
            return
        if node.get("binary"):
            print(f"tail: cannot display binary file: {path}")
            return

        lines = node["content"].splitlines()
        for line in lines[-n:]:
            print(line)


    def wc(self, args):
        """Подсчет строк, слов и символов в файле"""
        if not args:
            print("Usage: wc <path>")
            return

        path = args[0]

        if path.startswith("/"):
            path_components = [c for c in path.split("/") if c]
        else:
            path_components = list(self.vfs_cwd) + [c for c in path.split("/") if c]

        node = self._get_vfs_node(path_components)
        if node is None:
            print(f"wc: file not found: {path}")
            return
        if node.get("type") != "file":
            print(f"wc: not a file: {path}")
            return
        if node.get("binary"):
            print(f"wc: cannot count binary file: {path}")
            return

        content = node["content"]
        lines = content.splitlines()
        words = content.split()
        chars = len(content)

        print(f"{len(lines)} {len(words)} {chars} {path}")



    def touch(self, args):
        if not args:
            print("Usage: touch <path>")
            return

        path = args[0]

        if path.startswith("/"):
            path_components = [c for c in path.split("/") if c]
        else:
            path_components = list(self.vfs_cwd) + [c for c in path.split("/") if c]

        if not path_components:
            print("touch: invalid path")
            return

        *dir_components, filename = path_components

        dir_node = self._get_vfs_node(dir_components)
        if dir_node is None or dir_node.get("type") != "dir":
            print(f"touch: no such directory: {'/' + '/'.join(dir_components) if dir_components else '/'}")
            return

        # Проверить, существует ли элемент с таким именем
        existing = dir_node["children"].get(filename)

        if existing:
            if existing.get("type") == "file":
                # Файл уже есть, обновляем время модификации в памяти
                existing["modified"] = True
                return
            else:
                print(f"touch: cannot create file '{filename}': a directory with that name exists")
                return

        dir_node["children"][filename] = {
            "type": "file",
            "content": "",
            "binary": False,
            "modified": True
        }

        print(f"File created in VFS: {'/' + '/'.join(path_components)}")




    def execute_command(self, user_input, from_script=False):
        command, args = self.parser(user_input)
        if command is None:
            return

        if from_script:
            print(self.get_prompt() + user_input)

        if command == "ls":
            try:
                self.ls(args)
            except Exception as e:
                print(f"Error executing ls: {e}")
            return
        if command == "cd":
            try:
                self.cd(args)
            except Exception as e:
                print(f"Error executing cd: {e}")
            return
        if command == "exit":
            self.exit()
            return
        if command == "tail":
            try:
                self.tail(args)
            except Exception as e:
                print(f"Error executing tail: {e}")
            return
        if command == "wc":
            try:
                self.wc(args)
            except Exception as e:
                print(f"Error executing wc: {e}")
            return
        if command == "touch":
            try:
                self.touch(args)
            except Exception as e:
                print(f"Error executing touch: {e}")
            return
        print(f"Command not found: {command}")

    def run_script(self):
        if not os.path.exists(self.script_path):
            print(f"Startup script not found: {self.script_path}")
            return

        with open(self.script_path, "r", encoding="utf-8") as f:
            for lineno, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line or line.startswith("#"):
                    # пропускаем пустые строки и комментарии
                    continue
                try:
                    self.execute_command(line, from_script=True)
                except Exception as e:
                    print(f"Error while executing script line {lineno}: '{line}' -> {e}")

    def run(self):
        # Отладочный вывод параметров и состояния VFS
        print("=== Debug info: emulator started with parameters ===")
        print(f"VFS source path: {self.vfs_source_path}")
        print(f"Startup script path: {self.script_path}")
        print("====================================================\n")

        try:
            self.load_vfs()
        except VFSLoadError:
            pass

        self.run_script()

        while self.running:
            user_input = input(self.get_prompt())
            self.execute_command(user_input)


def main():
    parser = argparse.ArgumentParser(description="Simple CLI emulator with in-memory VFS")
    parser.add_argument("--vfs", required=True, help="Path to the physical location of VFS (directory)")
    parser.add_argument("--script", required=True, help="Path to the startup script")

    args = parser.parse_args()

    cli = SimpleCLI(vfs_path=args.vfs, script_path=args.script)
    cli.run()


if __name__ == "__main__":
    main()


