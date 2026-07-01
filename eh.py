import os
import sys
import argparse
import subprocess
import json
from pathlib import Path

def parse_arguments():
    parser = argparse.ArgumentParser(description="Универсальный CLI-инструмент для скачивания и сжатия артбуков с любых сайтов.")
    parser.add_argument("url", type=str, help="Ссылка на галерею/альбом")
    parser.add_argument("output", type=str, help="Путь для сохранения")
    parser.add_argument("-c", "--compressed", action="store_true", 
                        help="Включить оптимизацию картинок в WebP на лету")
    return parser.parse_args()

def main():
    args = parse_arguments()
    
    target_dir = Path(args.output)
    target_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"[*] Целевая папка: {target_dir}")
    
    # Базовая конфигурация путей с чистым форматированием
    config_data = {
        "base-directory": str(target_dir),
        "extractor": {
            "base": {
                "directory": [""],
                "directory-arguments": [],
                "filename": "{title}/{num:03d}.{extension}",
                "sleep": 0.3
            }
        },
        "output": {
            "text-format": "[{category}] [{title}] Скачан файл {filename}"
        }
    }
    
    # Список сайтов, у которых мы полностью убираем создание подпапок сайтов
    target_sites = ["ehentai", "exhentai", "danbooru", "yandere", "gelbooru", "pinterest", "twitter", "pixiv"]
    
    for site in target_sites:
        config_data["extractor"][site] = {
            "directory": [""],
            "directory-arguments": [],
            "filename": "{title}/{num:03d}.{extension}"
        }
    
    # Если включено сжатие
    if args.compressed:
        print("[*] Флаг -c активен: Включаю WebP-оптимизацию (Качество 80%, Max 1280px)...")
        
        # Конфигурируем постпроцессоры строго по документации gallery-dl
        config_data["postprocessor"] = {
            "image:resize": {
                "max-width": 1280,
                "max-height": 1280
            },
            "image:format": {
                "extension": "webp",
                "quality": 80,
                "method": 4
            }
        }
        
        # downloader теперь просто пинает эти два постпроцессора на выполнение
        config_data["downloader"] = {
            "postprocessor": ["image:resize", "image:format"],
            "postprocessor-directory": str(target_dir)
        }
        
        # Принудительно дублируем запуск для всех экстракторов
        config_data["extractor"]["base"]["postprocessor"] = ["image:resize", "image:format"]
        for site in target_sites:
            config_data["extractor"][site]["postprocessor"] = ["image:resize", "image:format"]
            
    else:
        print("[*] Скачивание в оригинальном качестве (без сжатия)...")

    # Создание временного файла конфигурации
    config_path = Path(__file__).parent / "temp_config.json"
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config_data, f, ensure_ascii=False, indent=4)
        
    command = [
        "python", "-m", "gallery_dl",
        "--config", str(config_path),
        args.url
    ]
    
    try:
        print("[*] Запуск скачивания...")
        result = subprocess.run(command, check=True)
        if result.returncode == 0:
            print("\n[+] Всё готово!")
    except FileNotFoundError:
        print("\n[-] Ошибка: gallery-dl не найден.")
    except subprocess.CalledProcessError:
        print("\n[-] Произошла ошибка во время работы утилиты.")
    finally:
        if config_path.exists():
            os.remove(config_path)

if __name__ == "__main__":
    main()