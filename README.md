[Русский](README.md) | [English](README.en.md)

# nfqws2-flowseal

![License](https://img.shields.io/github/license/klaymm/nfqws2-flowseal) ![Platform](https://img.shields.io/badge/platform-Keenetic%20%7C%20Netcraze-blue)

Сборка nfqws2 для роутеров Keenetic и Netcraze, с которой через роутер работают Discord, включая голосовые каналы, и YouTube. nfqws2 - программа из проекта [zapret2](https://github.com/bol-van/zapret2): она меняет первые пакеты соединения так, чтобы система блокировок провайдера не узнала сайт.

Обход работает на самом роутере, на телефоны и компьютеры ничего ставить не нужно. В сборку входят 26 стратегий и списки сайтов из предварительного выпуска [Flowseal 2.0.0-rc2](https://github.com/Flowseal/zapret-discord-youtube/releases/tag/2.0.0-rc2) для zapret2. Стратегия - это набор приёмов обхода, по умолчанию включена ALT11. Пакет nfqws2 берётся из [nfqws2-keenetic](https://github.com/nfqws/nfqws2-keenetic), а веб-интерфейс переделан из [nfqws-keenetic-web](https://github.com/nfqws/nfqws-keenetic-web).

## Возможности

- **Обход на роутере** - Discord (включая голосовые каналы) и YouTube работают на всех устройствах в сети
- **Стратегии Flowseal** - в том числе новые ALT14, FAKE TLS AUTO ALT4, YouTube WS и WS2
- **Веб-интерфейс** - смена стратегии, свои сайты в `user.list`, пароль и автообновление, у непонятных мест есть подсказки "?"
- **Выбор устройств** - все, только устройства из политики доступа роутера или все, кроме них
- **Команда `nfqws2-flowseal`** - то же самое по SSH
- **Автообновление** - сборка может обновляться сама раз в сутки

## Установка

Нужен Entware, менеджер пакетов для роутера ([во встроенную память](https://help.keenetic.com/hc/ru/articles/360021888880) или [на флешку](https://help.keenetic.com/hc/ru/articles/360021214160)), и компонент "Модули ядра подсистемы Netfilter" в веб-интерфейсе роутера. Зайдите на роутер по SSH, наберите `exec sh` и выполните:

```
opkg update && opkg install ca-certificates wget-ssl && wget -qO- https://raw.githubusercontent.com/klaymm/nfqws2-flowseal/main/install.sh | sh
```

Скрипт всё поставит и спросит про автообновление и пароль для веб-интерфейса. Если первый `opkg update` висит дольше минуты, прервите его (Ctrl+C) и запустите команду снова.

## Использование

Веб-интерфейс открывается на порту 90 роутера, например `http://192.168.1.1:90`. Там вы можете сменить стратегию, если ALT11 не помогает, дописать свои сайты в `user.list`, задать пароль и включить автообновление. То же доступно по SSH:

```
nfqws2-flowseal status              что стоит и работает ли nfqws2
nfqws2-flowseal strategy            список стратегий
nfqws2-flowseal strategy alt5       включить другую стратегию
nfqws2-flowseal policy              политики роутера и выбор устройств
nfqws2-flowseal password off        входить без пароля, если он забыт
```

Какие устройства обрабатывать, выбирается на вкладке "Стратегия": все, только устройства из политики доступа роутера или все, кроме них. Конфиг вручную не правьте, сборка его перезаписывает.

## Обновление и удаление

Новая версия сборки ставится командой `nfqws2-flowseal update`, а `nfqws2-flowseal update --check` покажет, что изменится. Чтобы сборка обновлялась сама раз в сутки, выполните `nfqws2-flowseal autoupdate on`, выключается командой `autoupdate off`. Удалить всё можно командой `nfqws2-flowseal remove`.

## Чего не умеет

Предыдущая сборка проверялась на Netcraze Ultra. Game Filter из Flowseal отключён. В YouTube WS и WS2 компенсация окна TCP на длинных соединениях ограничена захватом пакетов на роутере. [Особенности стратегий](docs/strategies.md)

## Лицензия

[MIT](LICENSE). Списки, фейки и Lua-файлы в `flowseal/` и веб-интерфейс в `web/` взяты из других проектов и распространяются по их лицензиям (тоже MIT), тексты лежат в этих папках.
