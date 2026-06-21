// 1. IMPORT SEMUA LIBRARY YANG DIBUTUHKAN
const express = require('express');
const jwt = require('jsonwebtoken');
const bcrypt = require('bcryptjs');
const multer = require('multer');
const path = require('path');
const fs = require('fs');
const db = require('./db'); // Pastikan koneksi database sudah benar di db.js
require('dotenv').config();

// 2. INISIALISASI APP (INI SANGAT PENTING)
const app = express();
const SECRET_KEY = "kunci_rahasia_makanan";

// 3. MIDDLEWARE
app.use(express.json());
app.use('/uploads', express.static('uploads')); // Akses gambar via browser

// Middleware Otorisasi JWT
const authenticateToken = (req, res, next) => {
  const authHeader = req.headers['authorization'];
  const token = authHeader && authHeader.split(' ')[1];
  
  if (!token) return res.status(401).json({ message: "Token hilang" });
  
  jwt.verify(token, SECRET_KEY, (err, user) => {
    if (err) return res.status(403).json({ message: "Token tidak valid" });
    req.user = user;
    next();
  });
};

// 4. KONFIGURASI MULTER (UPLOAD GAMBAR)
const storage = multer.diskStorage({
  destination: (req, file, cb) => {
    const dir = './uploads';
    if (!fs.existsSync(dir)) fs.mkdirSync(dir);
    cb(null, dir);
  },
  filename: (req, file, cb) => {
    cb(null, Date.now() + path.extname(file.originalname));
  }
});
const upload = multer({ storage: storage });

// 5. ROUTES LOGIN
app.post('/login', async (req, res) => {
  const { email, password } = req.body;
  try {
    const [rows] = await db.execute('SELECT * FROM users WHERE email = ?', [email]);
    const user = rows[0];
    
    if (!user || !(await bcrypt.compare(password, user.password))) {
      return res.status(400).json({ message: "Kredensial salah" });
    }
    
    const token = jwt.sign({ id: user.id }, SECRET_KEY, { expiresIn: '1h' });
    res.json({ token });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// 6. ROUTES CRUD MAKANAN

// --- CREATE: Tambah Data Makanan ---
app.post('/makanan', authenticateToken, upload.single('gambar'), async (req, res) => {
  const { nama_makanan, kategori, harga, deskripsi } = req.body;
  const gambar = req.file ? req.file.filename : null;
  try {
    const [result] = await db.execute(
      'INSERT INTO makanan (nama_makanan, kategori, harga, deskripsi, gambar) VALUES (?, ?, ?, ?, ?)',
      [nama_makanan, kategori, harga, deskripsi, gambar]
    );
    res.status(201).json({ message: "Data makanan berhasil ditambah", id: result.insertId });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// --- READ ALL: Ambil Semua Data Makanan ---
app.get('/makanan', authenticateToken, async (req, res) => {
  try {
    const [rows] = await db.execute('SELECT * FROM makanan');
    // Menambahkan URL lengkap untuk gambar agar bisa diakses langsung
    const dataDenganUrl = rows.map(item => ({
      ...item,
      gambar_url: item.gambar ? `http://localhost:3000/uploads/${item.gambar}` : null
    }));
    res.json(dataDenganUrl);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// --- READ ONE: Ambil Satu Data Makanan Berdasarkan ID ---
app.get('/makanan/:id', authenticateToken, async (req, res) => {
  try {
    const [rows] = await db.execute('SELECT * FROM makanan WHERE id = ?', [req.params.id]);
    if (rows.length === 0) return res.status(404).json({ message: "Data tidak ditemukan" });
    
    const item = rows[0];
    item.gambar_url = item.gambar ? `http://localhost:3000/uploads/${item.gambar}` : null;
    res.json(item);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// --- UPDATE: Perbarui Data Makanan ---
app.put('/makanan/:id', authenticateToken, upload.single('gambar'), async (req, res) => {
  const { id } = req.params;
  const { nama_makanan, kategori, harga, deskripsi } = req.body;
  try {
    // Cek apakah data ada
    const [existing] = await db.execute('SELECT * FROM makanan WHERE id = ?', [id]);
    if (existing.length === 0) return res.status(404).json({ message: "Data tidak ditemukan" });
    
    let query = 'UPDATE makanan SET nama_makanan = ?, kategori = ?, harga = ?, deskripsi = ?';
    let params = [
      nama_makanan || existing[0].nama_makanan,
      kategori || existing[0].kategori,
      harga || existing[0].harga,
      deskripsi || existing[0].deskripsi
    ];
    
    // Jika ada upload gambar baru
    if (req.file) {
      query += ', gambar = ?';
      params.push(req.file.filename);
      // Opsional: Hapus file gambar lama dari folder /uploads
      if (existing[0].gambar) {
        const oldPath = path.join(__dirname, 'uploads', existing[0].gambar);
        if (fs.existsSync(oldPath)) fs.unlinkSync(oldPath);
      }
    }
    
    query += ' WHERE id = ?';
    params.push(id);
    
    await db.execute(query, params);
    res.json({ message: "Data makanan berhasil diperbarui" });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// --- DELETE: Hapus Data Makanan dan File Gambarnya ---
app.delete('/makanan/:id', authenticateToken, async (req, res) => {
  const { id } = req.params;
  try {
    // Ambil info gambar sebelum data dihapus dari DB
    const [rows] = await db.execute('SELECT gambar FROM makanan WHERE id = ?', [id]);
    if (rows.length === 0) return res.status(404).json({ message: "Data tidak ditemukan" });
    
    // Hapus file fisik jika ada
    if (rows[0].gambar) {
      const filePath = path.join(__dirname, 'uploads', rows[0].gambar);
      if (fs.existsSync(filePath)) fs.unlinkSync(filePath);
    }
    
    // Hapus baris di database
    await db.execute('DELETE FROM makanan WHERE id = ?', [id]);
    res.json({ message: "Data makanan dan file gambar berhasil dihapus" });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// 7. JALANKAN SERVER
const PORT = 3000;
app.listen(PORT, '0.0.0.0', () => {
  console.log(`Server aktif di http://0.0.0.0:${PORT}`);
});