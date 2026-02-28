REQ_ID=$1
MASTER_ID=$2

if [ -z "$REQ_ID" ] || [ -z "$MASTER_ID" ]; then
    echo "Использование: ./race_test.sh <ID_заявки> <ID_мастера>"
    echo "Пример: ./race_test.sh 1 2"
    exit 1
fi

URL="http://localhost:8000/api/requests/$REQ_ID/take?user_id=$MASTER_ID"

echo "Отправка двух одновременных запросов на захват заявки #$REQ_ID мастером #$MASTER_ID..."
echo "--------------------------------------------------------"

# Запускаем два curl запроса в фоновом режиме одновременно
curl -s -i -X POST "$URL" > result1.txt &
curl -s -i -X POST "$URL" > result2.txt &

# Ждем завершения обоих запросов
wait

echo "Ответ первого запроса:"
head -n 1 result1.txt
grep -o '{"detail":"[^"]*"}' result1.txt || echo "Успех (200 OK)"

echo -e "\nОтвет второго запроса:"
head -n 1 result2.txt
grep -o '{"detail":"[^"]*"}' result2.txt || echo "Успех (200 OK)"

# Чистим временные файлы
rm result1.txt result2.txt

echo "--------------------------------------------------------"
echo "Тест завершен."