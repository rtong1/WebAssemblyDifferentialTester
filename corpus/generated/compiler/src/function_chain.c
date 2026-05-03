int square(int x) {
    return x * x;
}

__attribute__((export_name("entry")))
int entry() {
    return square(7);
}