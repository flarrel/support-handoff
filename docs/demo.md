# Shared mailbox walkthrough

Start the local queue and use the request in the [quick guide](quick-guide.md). The walkthrough covers routing, runbook import, clarification, review, and export.

## English

1. Submit the shared mailbox request. Check the suggested queue and the quoted runbook.
2. Import the [shared inbox runbook](../examples/docs-runbook.json) and submit the request again. Check that the new handoff quotes the imported instructions for the mailbox owner.
3. Clear **Affected resource** and submit. The handoff should ask which resource is affected. Add the mailbox address to prepare a draft for review.
4. Approve the complete draft and export its JSON file. Submit the same request with the same runbook again and check that the handoff ID stays the same.
5. For routing results, run `python3 -B evaluate.py`. The report lists the two cases where the classifier asked for details and an expected route was available.

## Bahasa Indonesia

1. Kirim contoh permintaan untuk email bersama. Cek tujuan handoff dan kutipan panduannya.
2. Impor [panduan email bersama](../examples/docs-runbook.json), lalu kirim ulang permintaannya. Cek apakah handoff baru mengutip petunjuk dari panduan yang diimpor untuk pemilik email.
3. Kosongkan **Affected resource**, lalu kirim. Aplikasi akan meminta alamat email yang terdampak. Isi alamatnya agar hasilnya bisa diperiksa.
4. Setujui hasil yang lengkap dan unduh file JSON-nya. Kirim ulang permintaan yang sama dengan panduan yang sama, lalu cek apakah ID handoff tetap sama.
5. Untuk melihat hasil uji pemilihan jalur, jalankan `python3 -B evaluate.py`. Laporan menampilkan dua kasus saat aplikasi meminta detail tambahan meski jalur yang diharapkan sudah ditentukan.
