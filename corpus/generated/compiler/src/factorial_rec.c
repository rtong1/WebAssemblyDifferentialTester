int fact(int n) {
    if (n <= 1) {
        return 1;
    }
    return n * fact(n - 1);
}

__attribute__((export_name("entry")))
int entry() {
    return fact(5);
}