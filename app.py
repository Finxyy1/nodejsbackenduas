from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from transformers import pipeline
from fuzzywuzzy import fuzz
import re

app = FastAPI(
    title="Bank Sampah Sungailiat NLP API",
    description="API chatbot FAQ untuk Bank Sampah Sungailiat",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# NLP pipeline (fallback)
chatbot_pipeline = pipeline(
    "text-generation",
    model="microsoft/DialoGPT-medium"
)

# FAQ Data
FAQ_DATA = {
    # Tentang Bank Sampah
    "Apa itu Bank Sampah Sungailiat?":
        "Bank Sampah Sungailiat adalah program pengelolaan sampah berbasis masyarakat "
        "di Sungailiat, Bangka Belitung, yang bertujuan mengurangi sampah melalui daur "
        "ulang dan memberikan nilai ekonomis bagi nasabah.",

    "Apa tujuan Bank Sampah Sungailiat?":
        "Tujuan utama Bank Sampah Sungailiat adalah mengurangi volume sampah yang masuk "
        "ke TPA, meningkatkan kesadaran masyarakat tentang pengelolaan sampah, serta "
        "memberikan manfaat ekonomi melalui tabungan sampah bagi nasabah.",

    "Dimana lokasi Bank Sampah Sungailiat?":
        "Bank Sampah Sungailiat berlokasi di Kecamatan Sungailiat, Kabupaten Bangka, "
        "Provinsi Kepulauan Bangka Belitung. Untuk alamat lengkap dan peta lokasi, "
        "silakan hubungi kantor Bank Sampah melalui kontak yang tersedia.",

    "Kapan Bank Sampah Sungailiat beroperasi?":
        "Bank Sampah Sungailiat beroperasi pada hari kerja, Senin sampai Jumat, "
        "mulai pukul 08.00 hingga 16.00 WIB. Jadwal bisa berubah pada hari libur "
        "nasional, jadi pastikan untuk menghubungi terlebih dahulu.",

    "Siapa yang mengelola Bank Sampah Sungailiat?":
        "Bank Sampah Sungailiat dikelola oleh pengurus yang terdiri dari masyarakat "
        "setempat dengan dukungan dari pemerintah daerah Kabupaten Bangka dan dinas "
        "terkait bidang lingkungan hidup.",

    # Pendaftaran & Keanggotaan
    "Bagaimana cara menjadi nasabah Bank Sampah Sungailiat?":
        "Anda dapat mendaftar sebagai nasabah dengan mengunjungi kantor Bank Sampah "
        "Sungailiat di Sungailiat, membawa KTP, dan mengisi formulir pendaftaran. "
        "Setelah itu, Anda bisa menyetor sampah yang sudah dipilah.",

    "Apa syarat menjadi nasabah Bank Sampah?":
        "Syarat menjadi nasabah cukup mudah: (1) Warga Sungailiat atau sekitarnya, "
        "(2) Membawa fotokopi KTP, (3) Mengisi formulir pendaftaran, dan (4) Bersedia "
        "memilah sampah sebelum menyetorkan ke Bank Sampah.",

    "Apakah pendaftaran nasabah gratis?":
        "Ya, pendaftaran sebagai nasabah Bank Sampah Sungailiat sepenuhnya gratis. "
        "Tidak ada biaya pendaftaran maupun iuran bulanan yang dikenakan.",

    "Apakah anak-anak bisa menjadi nasabah?":
        "Bisa! Bank Sampah Sungailiat menerima nasabah dari segala usia, termasuk "
        "anak-anak. Untuk nasabah di bawah umur, pendaftaran bisa dilakukan oleh "
        "orang tua atau wali. Program ini juga mendukung edukasi lingkungan sejak dini.",

    # Layanan & Operasional
    "Apa saja layanan Bank Sampah Sungailiat?":
        "Layanan Bank Sampah Sungailiat meliputi pengumpulan sampah terpilah "
        "(plastik, kertas, logam), penimbangan sampah, pencatatan tabungan sampah, "
        "serta edukasi tentang pengelolaan sampah dan daur ulang.",

    "Bagaimana cara menyetor sampah?":
        "Caranya mudah: (1) Pilah sampah Anda di rumah berdasarkan jenisnya, "
        "(2) Bawa sampah yang sudah dipilah ke Bank Sampah, (3) Petugas akan "
        "menimbang dan mencatat berat sampah, (4) Nilai sampah akan ditambahkan "
        "ke buku tabungan sampah Anda.",

    "Bagaimana cara mengambil uang dari tabungan sampah?":
        "Anda bisa mengambil saldo tabungan sampah dengan datang langsung ke kantor "
        "Bank Sampah Sungailiat dan menunjukkan buku tabungan. Pencairan bisa "
        "dilakukan kapan saja selama jam operasional.",

    "Apakah ada layanan jemput sampah?":
        "Untuk saat ini, nasabah diharapkan membawa sampah langsung ke lokasi Bank "
        "Sampah. Namun, untuk penyetoran dalam jumlah besar atau komunitas, bisa "
        "menghubungi pihak Bank Sampah untuk pengaturan penjemputan khusus.",

    # Jenis Sampah
    "Jenis sampah apa saja yang diterima?":
        "Bank Sampah Sungailiat menerima berbagai jenis sampah terpilah, antara lain: "
        "(1) Plastik — botol, gelas, kantong, ember, (2) Kertas — koran, majalah, "
        "kardus, HVS, (3) Logam — kaleng, besi, aluminium, (4) Kaca — botol kaca, "
        "gelas kaca, (5) Elektronik — baterai, kabel, komponen kecil.",

    "Apakah sampah organik diterima?":
        "Bank Sampah Sungailiat fokus pada sampah anorganik yang bisa didaur ulang. "
        "Sampah organik seperti sisa makanan dan daun sebaiknya diolah sendiri "
        "menjadi kompos di rumah. Namun, pihak Bank Sampah bisa memberikan panduan "
        "cara membuat kompos.",

    "Apakah sampah elektronik diterima?":
        "Ya, beberapa jenis sampah elektronik kecil seperti baterai bekas, kabel, "
        "dan komponen elektronik kecil diterima. Untuk barang elektronik besar "
        "seperti TV atau kulkas, silakan hubungi pihak Bank Sampah terlebih dahulu.",

    "Bagaimana cara memilah sampah yang benar?":
        "Cara memilah sampah yang benar: (1) Pisahkan sampah basah (organik) dan "
        "kering (anorganik), (2) Kelompokkan sampah kering berdasarkan jenis: plastik, "
        "kertas, logam, dan kaca, (3) Bersihkan sampah dari sisa makanan atau cairan, "
        "(4) Keringkan sampah sebelum disetorkan, (5) Masukkan ke wadah berbeda "
        "sesuai jenisnya.",

    "Sampah apa yang tidak boleh disetorkan?":
        "Sampah yang tidak diterima antara lain: sampah medis (jarum suntik, perban), "
        "sampah B3 (limbah kimia, pestisida), sampah basah yang belum dikeringkan, "
        "dan popok/pembalut bekas.",

    # Harga & Tabungan
    "Berapa harga sampah per kilogram?":
        "Harga sampah bervariasi tergantung jenisnya. Sebagai gambaran umum: "
        "Plastik Rp 1.000–3.000/kg, Kertas/Kardus Rp 1.500–2.500/kg, "
        "Logam/Besi Rp 3.000–5.000/kg, Aluminium Rp 8.000–12.000/kg, "
        "Botol Kaca Rp 500–1.500/kg. Harga bisa berubah sesuai harga pasar.",

    "Bagaimana sistem tabungan di Bank Sampah?":
        "Sistem tabungan Bank Sampah mirip dengan bank konvensional. Setiap kali "
        "Anda menyetor sampah, beratnya dicatat dan dikonversi menjadi nilai uang. "
        "Nilai ini disimpan di buku tabungan Anda dan bisa dicairkan kapan saja.",

    "Apakah ada minimal setor sampah?":
        "Tidak ada minimal setor. Anda bisa menyetorkan sampah berapapun jumlahnya. "
        "Namun, disarankan untuk mengumpulkan terlebih dahulu agar proses penyetoran "
        "lebih efisien.",

    # Edukasi & Lingkungan
    "Apa manfaat Bank Sampah bagi lingkungan?":
        "Manfaat Bank Sampah sangat besar bagi lingkungan: (1) Mengurangi volume "
        "sampah di TPA, (2) Mengurangi pencemaran tanah dan air, (3) Menghemat "
        "sumber daya alam melalui daur ulang, (4) Mengurangi emisi gas rumah kaca, "
        "(5) Menciptakan lingkungan yang lebih bersih dan sehat.",

    "Apakah ada program edukasi dari Bank Sampah?":
        "Ya! Bank Sampah Sungailiat aktif menyelenggarakan program edukasi seperti: "
        "sosialisasi pengelolaan sampah ke sekolah dan masyarakat, pelatihan daur "
        "ulang dan pembuatan kompos, kampanye pengurangan penggunaan plastik, serta "
        "workshop kerajinan dari bahan daur ulang.",

    "Apa itu 3R dalam pengelolaan sampah?":
        "3R adalah prinsip pengelolaan sampah yang terdiri dari: (1) Reduce — "
        "mengurangi penggunaan barang yang menghasilkan sampah, (2) Reuse — "
        "menggunakan kembali barang yang masih bisa dipakai, (3) Recycle — "
        "mendaur ulang sampah menjadi produk baru yang bermanfaat.",

    "Bagaimana cara mengurangi sampah plastik?":
        "Beberapa tips mengurangi sampah plastik: (1) Bawa tas belanja sendiri, "
        "(2) Gunakan botol minum isi ulang, (3) Hindari sedotan plastik sekali pakai, "
        "(4) Pilih produk dengan kemasan minimal, (5) Gunakan wadah makanan sendiri "
        "saat beli makanan.",

    # Aplikasi & Teknologi
    "Apakah Bank Sampah punya aplikasi?":
        "Ya, Bank Sampah Sungailiat memiliki aplikasi mobile untuk memudahkan nasabah. "
        "Melalui aplikasi ini, Anda bisa melihat daftar jenis sampah yang diterima, "
        "mengecek informasi terkait Bank Sampah, serta berkonsultasi melalui fitur "
        "chat seperti yang sedang Anda gunakan sekarang.",

    "Bagaimana cara menggunakan aplikasi Bank Sampah?":
        "Untuk menggunakan aplikasi: (1) Login dengan akun yang sudah terdaftar, "
        "(2) Lihat daftar jenis sampah dan harganya di menu utama, "
        "(3) Gunakan fitur chat ini untuk bertanya seputar Bank Sampah, "
        "(4) Kelola data sampah melalui fitur CRUD yang tersedia.",

    "Bagaimana cara login ke aplikasi?":
        "Untuk login, gunakan email dan password yang sudah didaftarkan. Jika belum "
        "punya akun, hubungi petugas Bank Sampah Sungailiat untuk dibuatkan akun. "
        "Pastikan email dan password yang dimasukkan sudah benar.",

    "Apa saja fitur yang ada di aplikasi?":
        "Fitur utama aplikasi Bank Sampah meliputi: (1) Login dan autentikasi, "
        "(2) Melihat daftar data sampah beserta gambarnya, (3) Menambah data sampah "
        "baru, (4) Mengedit dan menghapus data sampah, (5) Chatbot FAQ untuk "
        "bertanya seputar Bank Sampah.",

    # Kontak & Bantuan
    "Bagaimana cara menghubungi Bank Sampah Sungailiat?":
        "Anda bisa menghubungi Bank Sampah Sungailiat melalui beberapa cara: "
        "datang langsung ke kantor di Sungailiat, menghubungi melalui nomor telepon "
        "yang tersedia di papan informasi, atau melalui fitur chat di aplikasi ini.",

    "Saya punya saran untuk Bank Sampah, bagaimana caranya?":
        "Kami sangat menghargai saran dan masukan Anda! Anda bisa menyampaikan saran "
        "melalui: kotak saran di kantor Bank Sampah, menghubungi petugas secara "
        "langsung, atau menyampaikannya melalui fitur chat di aplikasi ini.",

    "Apa yang harus dilakukan jika lupa password aplikasi?":
        "Jika Anda lupa password aplikasi, silakan hubungi petugas Bank Sampah "
        "Sungailiat untuk mereset password akun Anda. Bawa KTP untuk verifikasi "
        "identitas Anda.",

    # Daur Ulang & Kerajinan
    "Apa saja produk daur ulang yang dihasilkan?":
        "Beberapa produk daur ulang yang bisa dihasilkan dari sampah antara lain: "
        "kerajinan tangan dari plastik bekas, pupuk kompos dari sampah organik, "
        "tas dan dompet dari bungkus kopi/deterjen, pot tanaman dari botol plastik, "
        "dan bahan baku industri daur ulang.",

    "Apakah ada pelatihan daur ulang sampah?":
        "Ya, Bank Sampah Sungailiat secara berkala mengadakan pelatihan daur ulang "
        "untuk masyarakat. Pelatihan meliputi pembuatan kerajinan dari sampah plastik, "
        "pembuatan kompos, dan teknik upcycling. Informasi jadwal pelatihan bisa "
        "ditanyakan ke petugas Bank Sampah.",

    # Umum / Sapaan
    "Halo":
        "Halo! 👋 Selamat datang di Bank Sampah Sungailiat. Ada yang bisa saya "
        "bantu? Silakan tanyakan apa saja seputar Bank Sampah, cara menyetor sampah, "
        "jenis sampah yang diterima, atau informasi lainnya.",

    "Terima kasih":
        "Sama-sama! 😊 Senang bisa membantu. Jika ada pertanyaan lain seputar "
        "Bank Sampah Sungailiat, jangan ragu untuk bertanya lagi ya!",

    "Siapa kamu?":
        "Saya adalah asisten virtual Bank Sampah Sungailiat. Saya di sini untuk "
        "membantu menjawab pertanyaan Anda seputar layanan, cara menyetor sampah, "
        "jenis sampah yang diterima, dan informasi lainnya tentang Bank Sampah.",
}

# Keyword Synonyms
KEYWORD_SYNONYMS = {
    "cara": ["bagaimana", "gimana", "caranya", "gmn", "how"],
    "daftar": ["mendaftar", "daftar", "registrasi", "register", "gabung"],
    "setor": ["menyetor", "setor", "kirim", "antar", "bawa"],
    "harga": ["harga", "tarif", "biaya", "berapa", "price"],
    "sampah": ["sampah", "limbah", "barang bekas", "rongsok", "waste"],
    "jenis": ["jenis", "tipe", "macam", "kategori", "type"],
    "lokasi": ["lokasi", "alamat", "dimana", "tempat", "where"],
    "jam": ["jam", "waktu", "kapan", "jadwal", "operasional", "buka"],
    "tabungan": ["tabungan", "saldo", "uang", "simpanan", "saving"],
    "aplikasi": ["aplikasi", "app", "apps", "aplikasinya"],
    "login": ["login", "masuk", "sign in", "signin"],
}


class UserInput(BaseModel):
    message: str


def preprocess_input(message: str) -> str:
    """Normalize user input: lowercase, remove extra spaces, and handle basic
    synonyms."""
    message = re.sub(r'\s+', ' ', message.strip().lower())
    # Ganti sinonim
    for canonical, synonyms in KEYWORD_SYNONYMS.items():
        for synonym in synonyms:
            if synonym in message:
                message = message.replace(synonym, canonical)
    return message


def find_best_faq_match(user_message: str) -> tuple:
    """Find the best FAQ match using multiple fuzzy matching strategies."""
    best_match = None
    highest_score = 0
    processed_message = preprocess_input(user_message)

    for question in FAQ_DATA:
        # Preprocess pertanyaan FAQ
        processed_question = preprocess_input(question)

        # Fuzzy matching
        partial_score = fuzz.partial_ratio(processed_message, processed_question)
        token_sort_score = fuzz.token_sort_ratio(processed_message, processed_question)
        ratio_score = fuzz.ratio(processed_message, processed_question)

        # Weighted average score
        combined_score = (
            partial_score * 0.5
            + token_sort_score * 0.3
            + ratio_score * 0.2
        )

        if combined_score > 65 and combined_score > highest_score:
            best_match = question
            highest_score = combined_score

    # Fallback: keyword matching
    if not best_match:
        user_words = set(processed_message.split())
        for question in FAQ_DATA:
            processed_question = preprocess_input(question)
            question_words = set(processed_question.split())
            common_keywords = user_words.intersection(question_words)
            if len(common_keywords) >= 2 and len(common_keywords) > highest_score:
                best_match = question
                highest_score = 70  # Arbitrary score for keyword match

    return best_match, highest_score


@app.post("/chat")
async def chat(user_input: UserInput):
    user_message = user_input.message.strip()

    if not user_message:
        raise HTTPException(status_code=400, detail="Pesan tidak boleh kosong.")

    # Cari FAQ terbaik
    best_match, score = find_best_faq_match(user_message)
    if best_match and score > 65:
        return {"response": FAQ_DATA[best_match]}

    # Fallback NLP
    try:
        response = chatbot_pipeline(
            user_message,
            max_length=150,
            num_return_sequences=1,
            do_sample=True,
            top_p=0.9,
            temperature=0.7,
            pad_token_id=chatbot_pipeline.tokenizer.eos_token_id
        )[0]["generated_text"]

        # Hapus input dari output
        if response.startswith(user_message):
            response = response[len(user_message):].strip()

        return {
            "response": response or "Maaf, saya tidak bisa menghasilkan respons yang sesuai. "
            "Coba tanyakan hal lain seputar Bank Sampah Sungailiat."
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing request: {str(e)}"
        )


@app.get("/faq")
async def faq():
    """Mengembalikan semua FAQ yang tersedia."""
    return FAQ_DATA


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "ok",
        "message": "Bank Sampah Sungailiat NLP API is running",
        "endpoints": {
            "POST /chat": "Kirim pesan untuk mendapat jawaban",
            "GET /faq": "Lihat semua FAQ yang tersedia",
        }
    }