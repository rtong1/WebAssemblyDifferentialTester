__attribute__((export_name("entry")))
int entry() {
    int x = 3;
    return (x << 4) + (64 >> 2);
}