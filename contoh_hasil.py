# === Kode Hasil Kompilasi Bahasa Sunda ===

ngaran = 'Asep'
umur = 20
print('Wilujeng sumping,', 'Asep')
print('Umur:', 20)
a = 10
b = 3
print('Tambah:', 13)
print('Kurang:', 7)
print('Kali:', 30)
print('Bagi:', 3.3333333333333335)
print('Modulo:', 1)
nilai = 85
if False:
    print('Peunteun: A - Luar biasa!')
elif True:
    print('Peunteun: B - Sae pisan!')
elif True:
    print('Peunteun: C - Lumayan')
else:
    print('Peunteun: D - Kedah diajar deui')
print('Itungan mundur:')
n = 5
while (n > 0):
    print(n)
    n = (n - 1)
print('Réngsé!')
print('Daftar buah:')
buah_list = ['Mangga', 'Alpukat', 'Nanas', 'Jambu']
for buah in buah_list:
    print('-', buah)
def tambahkeun(x, y):
    return (x + y)

def faktorial(n):
    if (n <= 1):
        return 1
    else:
        return (n * faktorial((n - 1)))

hasil = tambahkeun(7, 8)
print('7 + 8 =', hasil)
print('Faktorial 5 =', faktorial(5))
status = True
print('Statusna leres (True)')
salam = 'Sampurasun!'
print('Sampurasun!')
