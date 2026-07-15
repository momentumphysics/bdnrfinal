from flask import Flask, render_template, request, redirect, url_url_for, flash
from pymongo import MongoClient
from bson.objectid import ObjectId
from datetime import datetime

app = Flask(__name__)
app.secret_key = "kunci_rahasia_apotek"

# Koneksi ke MongoDB
client = MongoClient("mongodb://localhost:27017/")
db = client["apotek_db"]
koleksi_obat = db["medicines"]
koleksi_transaksi = db["transactions"]

# Batas minimal stok untuk memicu peringatan (Low Stock Warning)
BATAS_MINIMAL_STOK = 10

# PAGE 1: Halaman Utama - Menampilkan Semua Obat & Fitur Pencarian
@app.route('/')
def index():
    query_pencarian = request.args.get('search', '')
    kategori = request.args.get('kategori', '')

    filter_query = {}
    if query_pencarian:
        filter_query['nama'] = {'$regex': query_pencarian, '$options': 'i'}
    if kategori:
        filter_query['kategori'] = kategori

    daftar_obat = list(koleksi_obat.find(filter_query))
    return render_template('index.html', daftar_obat=daftar_obat, batas_stok=BATAS_MINIMAL_STOK, query_pencarian=query_pencarian, kategori=kategori)

# PAGE 2: Halaman Tambah Obat (CRUD - Create)
@app.route('/obat/tambah', methods=['GET', 'POST'])
def tambah_obat():
    if request.method == 'POST':
        nama = request.form['nama']
        kategori = request.form['kategori']
        stok = int(request.form['stok'])
        harga = int(request.form['harga'])

        data_obat = {
            "nama": nama,
            "kategori": kategori,
            "stok": stok,
            "harga": harga
        }
        koleksi_obat.insert_one(data_obat)
        return redirect(url_for('index'))
    return render_template('tambah.html')

# PAGE 3: Halaman Edit Obat (CRUD - Update)
@app.route('/obat/edit/<id>', methods=['GET', 'POST'])
def edit_obat(id):
    id_objek = ObjectId(id)
    if request.method == 'POST':
        nama = request.form['nama']
        kategori = request.form['kategori']
        stok = int(request.form['stok'])
        harga = int(request.form['harga'])

        koleksi_obat.update_one(
            {"_id": id_objek},
            {"$set": {"nama": nama, "kategori": kategori, "stok": stok, "harga": harga}}
        )
        return redirect(url_for('index'))

    obat = koleksi_obat.find_one({"_id": id_objek})
    return render_template('edit.html', obat=obat)

# Aksi Hapus Obat (CRUD - Delete)
@app.route('/obat/hapus/<id>')
def hapus_obat(id):
    koleksi_obat.delete_one({"_id": ObjectId(id)})
    return redirect(url_for('index'))

# PAGE 4: Halaman Transaksi Penjualan & Riwayat (Fitur Tambahan: Relasi Antar Koleksi)
@app.route('/transaksi', methods=['GET', 'POST'])
def transaksi():
    if request.method == 'POST':
        obat_id = request.form['obat_id']
        jumlah = int(request.form['jumlah'])

        obat = koleksi_obat.find_one({"_id": ObjectId(orbit_id)})

        if obat and obat['stok'] >= jumlah:
            # Otomatis mengurangi stok obat saat transaksi sukses
            koleksi_obat.update_one(
                {"_id": ObjectId(obat_id)},
                {"$inc": {"stok": -jumlah}}
            )

            # Menyimpan data transaksi dengan referensi ID obat (Relasi Antar Koleksi)
            data_transaksi = {
                "obat_id": ObjectId(obat_id),
                "nama_obat_snapshot": obat['nama'],
                "jumlah": jumlah,
                "total_harga": obat['harga'] * jumlah,
                "tanggal": datetime.now()
            }
            koleksi_transaksi.insert_one(data_transaksi)
            flash("Transaksi berhasil diproses.", "success")
        else:
            flash("Transaksi gagal. Stok obat tidak mencukupi.", "danger")

        return redirect(url_for('transaksi'))

    daftar_obat = list(koleksi_obat.find())
    # Mengambil riwayat transaksi untuk ditampilkan
    riwayat_transaksi = list(koleksi_transaksi.find().sort("tanggal", -1))
    return render_template('transaksi.html', daftar_obat=daftar_obat, riwayat_transaksi=riwayat_transaksi)

if __name__ == '__main__':
    app.run(debug=True)
