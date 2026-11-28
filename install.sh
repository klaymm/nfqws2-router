#!/opt/bin/sh

archive_src() {
  [ "$#" -eq 1 ] && [ -f "$1" ] && printf '%s\n' "${1%/build.conf}"
}

main() {
  PATH=/opt/sbin:/opt/bin:/opt/usr/bin:/usr/sbin:/usr/bin:/sbin:/bin
  export PATH
  url=https://github.com/klaymm/nfqws2-router/archive/refs/heads/main.tar.gz
  legacy_url=https://github.com/klaymm/nfqws2-flowseal/archive/refs/heads/main.tar.gz

  if [ ! -x /opt/bin/opkg ]; then
    echo "Нужен Entware: https://help.keenetic.com/hc/ru/articles/360021888880" >&2
    exit 1
  fi

  mkdir -p /opt/tmp
  work=$(mktemp -d /opt/tmp/nfqws2-router.XXXXXX) || exit 1
  trap 'rm -rf "$work"' EXIT

  echo "Скачиваю сборку nfqws2-router"
  if ! wget -q -T 30 -t 3 -O "$work/build.tar.gz" "$url" &&
     ! wget -q -T 30 -t 3 -O "$work/build.tar.gz" "$legacy_url"; then
    echo "Не удалось скачать $url. Для HTTPS нужны пакеты ca-certificates и wget-ssl" >&2
    exit 1
  fi
  tar -xzf "$work/build.tar.gz" -C "$work" || exit 1

  src=$(archive_src "$work"/*/build.conf) || {
    echo "В архиве должен быть один build.conf" >&2
    exit 1
  }
  if [ ! -f "$src/nfqws2-router" ]; then
    echo "В архиве нет команды nfqws2-router" >&2
    exit 1
  fi
  sh "$src/nfqws2-router" install "$src" "$@" < /dev/null
}

main "$@"
