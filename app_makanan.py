from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from transformers import pipeline
from fuzzywuzzy import fuzz
import re

app = FastAPI(
    title="Makanan NLP API",
    description="API chatbot FAQ untuk informasi seputar Makanan",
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

# FAQ Data - Seputar Makanan
FAQ_DATA = {
    # Tentang Aplikasi
    "Apa itu aplikasi makanan ini?":
        "Aplikasi ini adalah platform informasi makanan yang menyediakan data lengkap "
        "tentang berbagai jenis makanan, termasuk nama, kategori, harga, deskripsi, "
        "dan gambar. Anda bisa mencari, menambah, dan mengelola data makanan dengan mudah.",

    "Apa tujuan aplikasi makanan ini?":
        "Tujuan aplikasi ini adalah menyediakan informasi lengkap tentang berbagai "
        "makanan, membantu pengguna menemukan makanan berdasarkan kategori, mengetahui "
        "harga, dan melihat deskripsi serta gambar makanan.",

    # Kategori Makanan
    "Apa saja kategori makanan yang tersedia?":
        "Kategori makanan yang tersedia antara lain: (1) Makanan Berat — nasi goreng, "
        "mie goreng, rendang, soto, dll, (2) Makanan Ringan/Snack — keripik, gorengan, "
        "kue-kue, (3) Minuman — jus, es teh, kopi, smoothie, (4) Dessert — es krim, "
        "puding, kue manis, (5) Makanan Tradisional — pempek, gudeg, rawon, sate.",

    "Apa itu makanan berat?":
        "Makanan berat adalah makanan utama yang biasanya dikonsumsi saat makan pagi, "
        "siang, atau malam. Contohnya nasi goreng, mie goreng, rendang, soto, ayam "
        "bakar, dan lain-lain. Makanan ini biasanya mengandung karbohidrat, protein, "
        "dan lemak yang cukup untuk memenuhi kebutuhan energi.",

    "Apa itu makanan ringan?":
        "Makanan ringan atau snack adalah makanan yang dikonsumsi di antara waktu makan "
        "utama. Contohnya keripik, gorengan (bakwan, tahu goreng, pisang goreng), "
        "kue-kue tradisional, dan camilan modern seperti donat atau roti.",

    "Apa saja makanan tradisional Indonesia?":
        "Indonesia memiliki beragam makanan tradisional dari berbagai daerah, antara lain: "
        "Rendang (Padang), Gudeg (Yogyakarta), Pempek (Palembang), Rawon (Jawa Timur), "
        "Soto Banjar (Kalimantan), Papeda (Papua), Babi Guling (Bali), Coto Makassar "
        "(Sulawesi), dan masih banyak lagi.",

    # Harga
    "Berapa harga makanan yang tersedia?":
        "Harga makanan bervariasi tergantung jenis dan kategorinya. Anda bisa melihat "
        "harga masing-masing makanan di halaman detail makanan pada aplikasi. Harga "
        "ditampilkan dalam format Rupiah (IDR).",

    "Apakah harga makanan bisa berubah?":
        "Ya, harga makanan bisa diperbarui oleh admin melalui fitur edit data makanan. "
        "Harga yang ditampilkan di aplikasi adalah harga terbaru yang sudah diupdate.",

    "Makanan apa yang paling murah?":
        "Harga makanan bervariasi tergantung data yang tersedia di aplikasi. Anda bisa "
        "melihat semua data makanan beserta harganya melalui menu daftar makanan dan "
        "membandingkan harganya sendiri.",

    # Fitur CRUD
    "Bagaimana cara menambah data makanan?":
        "Untuk menambah data makanan baru: (1) Login terlebih dahulu ke aplikasi, "
        "(2) Pilih menu tambah makanan, (3) Isi nama makanan, kategori, harga, dan "
        "deskripsi, (4) Upload gambar makanan jika ada, (5) Klik simpan untuk "
        "menyimpan data makanan baru.",

    "Bagaimana cara mengedit data makanan?":
        "Untuk mengedit data makanan: (1) Login ke aplikasi, (2) Pilih makanan yang "
        "ingin diedit dari daftar, (3) Klik tombol edit, (4) Ubah data yang diinginkan "
        "(nama, kategori, harga, deskripsi, atau gambar), (5) Klik simpan untuk "
        "menyimpan perubahan.",

    "Bagaimana cara menghapus data makanan?":
        "Untuk menghapus data makanan: (1) Login ke aplikasi, (2) Pilih makanan yang "
        "ingin dihapus dari daftar, (3) Klik tombol hapus, (4) Konfirmasi penghapusan. "
        "Data makanan beserta file gambarnya akan dihapus secara permanen.",

    "Bagaimana cara melihat daftar makanan?":
        "Anda bisa melihat semua daftar makanan setelah login ke aplikasi. Di halaman "
        "utama, semua data makanan akan ditampilkan beserta nama, kategori, harga, "
        "deskripsi, dan gambar makanan.",

    "Bagaimana cara mencari makanan tertentu?":
        "Anda bisa melihat detail makanan tertentu dengan memilih makanan dari daftar "
        "yang tersedia. Setiap makanan memiliki halaman detail yang menampilkan informasi "
        "lengkap termasuk gambar, deskripsi, dan harganya.",

    # Gambar Makanan
    "Apakah bisa upload gambar makanan?":
        "Ya! Saat menambah atau mengedit data makanan, Anda bisa mengupload gambar "
        "makanan. Format yang didukung antara lain JPG, JPEG, dan PNG. Gambar akan "
        "ditampilkan di halaman daftar dan detail makanan.",

    "Bagaimana cara mengganti gambar makanan?":
        "Untuk mengganti gambar: (1) Pilih makanan yang ingin diganti gambarnya, "
        "(2) Klik tombol edit, (3) Upload gambar baru, (4) Klik simpan. Gambar "
        "lama akan otomatis dihapus dan diganti dengan gambar baru.",

    # Nutrisi & Kesehatan
    "Apa saja makanan sehat yang direkomendasikan?":
        "Makanan sehat yang direkomendasikan antara lain: (1) Sayur-sayuran segar "
        "seperti bayam, brokoli, wortel, (2) Buah-buahan seperti pisang, apel, jeruk, "
        "(3) Protein seperti ikan, ayam tanpa kulit, tahu, tempe, (4) Karbohidrat "
        "kompleks seperti nasi merah, oat, ubi jalar, (5) Kacang-kacangan dan biji-bijian.",

    "Bagaimana tips memilih makanan yang baik?":
        "Tips memilih makanan yang baik: (1) Perhatikan kebersihan dan kesegaran bahan, "
        "(2) Pilih makanan dengan gizi seimbang, (3) Hindari makanan yang terlalu banyak "
        "pengawet atau MSG, (4) Perhatikan tanggal kadaluarsa, (5) Variasikan jenis "
        "makanan agar nutrisi terpenuhi.",

    "Apa perbedaan makanan organik dan non-organik?":
        "Makanan organik diproduksi tanpa pestisida sintetis, pupuk kimia, atau rekayasa "
        "genetika. Makanan non-organik mungkin menggunakan bahan-bahan tersebut dalam "
        "proses produksinya. Makanan organik umumnya dianggap lebih sehat dan ramah "
        "lingkungan, meskipun harganya biasanya lebih mahal.",

    # Aplikasi & Login
    "Bagaimana cara login ke aplikasi?":
        "Untuk login, gunakan email dan password yang sudah didaftarkan. Masukkan "
        "email dan password di halaman login, lalu klik tombol masuk. Jika belum "
        "punya akun, hubungi admin untuk dibuatkan akun.",

    "Apa saja fitur yang ada di aplikasi?":
        "Fitur utama aplikasi makanan meliputi: (1) Login dan autentikasi, "
        "(2) Melihat daftar data makanan beserta gambarnya, (3) Menambah data makanan "
        "baru dengan upload gambar, (4) Mengedit dan menghapus data makanan, "
        "(5) Chatbot FAQ untuk bertanya seputar makanan.",

    "Apa yang harus dilakukan jika lupa password?":
        "Jika Anda lupa password, silakan hubungi admin aplikasi untuk mereset "
        "password akun Anda. Berikan informasi email yang terdaftar untuk proses "
        "verifikasi.",

    # Umum / Sapaan
    "Halo":
        "Halo! 👋 Selamat datang di Aplikasi Makanan. Ada yang bisa saya bantu? "
        "Silakan tanyakan apa saja seputar makanan, kategori, harga, cara menggunakan "
        "aplikasi, atau informasi lainnya.",

    "Terima kasih":
        "Sama-sama! 😊 Senang bisa membantu. Jika ada pertanyaan lain seputar "
        "makanan atau penggunaan aplikasi, jangan ragu untuk bertanya lagi ya!",

    "Siapa kamu?":
        "Saya adalah asisten virtual Aplikasi Makanan. Saya di sini untuk membantu "
        "menjawab pertanyaan Anda seputar makanan, fitur aplikasi, cara mengelola "
        "data makanan, dan informasi lainnya.",
}

# Keyword Synonyms
KEYWORD_SYNONYMS = {
    "cara": ["bagaimana", "gimana", "caranya", "gmn", "how"],
    "tambah": ["menambah", "tambah", "buat", "input", "masukkan", "create", "add"],
    "edit": ["mengedit", "ubah", "rubah", "ganti", "perbarui", "update", "change"],
    "hapus": ["menghapus", "delete", "buang", "remove", "hilangkan"],
    "lihat": ["melihat", "tampilkan", "show", "cek", "check", "buka"],
    "harga": ["harga", "tarif", "biaya", "berapa", "price", "cost"],
    "makanan": ["makanan", "makan", "food", "menu", "masakan", "kuliner"],
    "kategori": ["kategori", "jenis", "tipe", "macam", "type", "category"],
    "gambar": ["gambar", "foto", "image", "picture", "photo", "pic"],
    "login": ["login", "masuk", "sign in", "signin"],
    "aplikasi": ["aplikasi", "app", "apps", "aplikasinya"],
    "sehat": ["sehat", "healthy", "bergizi", "nutritious", "nutrisi"],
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
            "Coba tanyakan hal lain seputar makanan."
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
        "message": "Makanan NLP API is running",
        "endpoints": {
            "POST /chat": "Kirim pesan untuk mendapat jawaban seputar makanan",
            "GET /faq": "Lihat semua FAQ yang tersedia",
        }
    }
