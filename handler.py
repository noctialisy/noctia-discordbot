import os, sys, json, shutil, subprocess, yaml


def main():
    commands = sys.argv

    if len(commands) <= 1:
        print('No command specified.')
        print('')

    else:
        with open('./settings.json', 'r', encoding='utf-8') as settings_file:
            string_settings = settings_file.read()
            settings = json.loads(string_settings)

            # 1. Define a custom representer to force '|' for multiline strings
            def literal_presenter(dumper, data):
                if "\n" in data:
                    # Strip trailing spaces on each line (PyYAML refuses '|' if trailing spaces exist)
                    cleaned_data = "\n".join(line.rstrip() for line in data.splitlines())
                    return dumper.represent_scalar("tag:yaml.org,2002:str", cleaned_data, style="|")
                return dumper.represent_scalar("tag:yaml.org,2002:str", data)

            yaml.add_representer(str, literal_presenter)
            

            for command in commands:
                if command == "delete":
                    subprocess.run('kubectl delete -f ./k8s_noctiabot.yaml')
                    exit()

                if command == "apply":
                    subprocess.run('kubectl apply -f ./k8s_noctiabot.yaml')
                    exit()
                
                if command == "build":
                    shutil.copy2('./kubernetes.yaml', 'k8s_noctiabot.yaml')
                    filedata = ""

                    with open('k8s_noctiabot.yaml', 'r', encoding='utf-8') as file:
                        filedata = file.read()

                        for key, value in settings.items():
                            filedata = filedata.replace('${'+key+'}', str(value))

                        manifest = {
                            "apiVersion": "v1",
                            "kind": "configMap",
                            "metadata": {"name": "main-settings"},
                            "data": {"settings.json": string_settings}
                        }
                        yaml_string = yaml.dump(manifest, sort_keys=False)

                        filedata = filedata.replace('${'+'config_map'+'}', yaml_string.strip())

                    with open('k8s_noctiabot.yaml', 'w', encoding='utf-8') as file:
                        file.write(filedata)

                    exit()

main()


