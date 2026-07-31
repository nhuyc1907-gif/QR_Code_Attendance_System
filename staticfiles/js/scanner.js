let scanned = false;

function resetScanner() {
    scanned = false;
    document.getElementById("result").innerHTML = "";
}

// tránh gay nhiễu quét nhiều qr nên cần phải reset trạng thái của nó sau khi quét xong


function onScanSuccess(decodedText) {
    if (scanned)
        return;
    scanned = true;
    // tránh quá nhiều lần 1 qr
    // scanner = true sẽ bỏ quan những lần quét trùng tiếp theo


    //Gửi dữ liệu lên server
    fetch("/scan/", {
        method: "POST",
        headers: {
            "Content-Type": "text/plain",
            "X-CSRFToken":
            document.querySelector("[name=csrfmiddlewaretoken]").value
        },
        body: decodedText
    })

        .then(response => response.json())
        .then(data => {

            console.log(data);

            if (data.success) {

                window.location.href = data.redirect;

            } else {

                alert(data.message);

            }

        });
}

function onScanFailure(error) {
// Hàm này chạy liên tục khi camera KHÔNG tìm thấy mã QR nào trong khung hình.
}

let scanner = new Html5QrcodeScanner(
    "reader",// Vùng hiển thị camera sẽ nằm trong thẻ div id="reader"
    {
        fps: 10,
        qrbox: 250
    }
);
// Kích hoạt camera chạy thực tế
scanner.render(onScanSuccess, onScanFailure);