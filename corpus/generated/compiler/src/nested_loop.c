__attribute__((export_name("entry")))
int entry() {
    int sum = 0;
    for (int i = 1; i <= 3; i++) {
        for (int j = 1; j <= 2; j++) {
            sum += i * j;
        }
    }
    return sum;
}